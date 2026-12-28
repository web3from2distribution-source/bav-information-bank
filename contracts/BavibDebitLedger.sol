// SPDX-License-Identifier: LicenseRef-Proprietary
// Copyright (c) 2026 Arshad Khalil Redd / DBPrecept. All rights reserved.
// Proprietary. See LICENSE. Public for scrutiny only; no deployment/use
// without written permission.
//
// BAV Information Bank — minimal debit ledger (reference only).
// UNAUDITED. NOT DEPLOYED. NO REAL MONEY. Do not deploy as-is.
//
// What it does: prepaid balance + bounded debit mandate + annual storage debit
// at $0.45/GB/year. The blockchain
// ledger records mandates, debits, and balances diligently; it cannot pull
// from a bank account or card. Fiat debit (ACH/card) happens off-chain
// through a licensed processor/bank, which may credit prepaid balance
// only after settlement. See docs/DEBIT-PAYMENTS.md.
//
// Bounded authority: a debit is valid only inside a payer-created mandate
// (per-debit cap, total cap, expiry, revocable). No mandate, no debit.
// Owner can pause debits and withdraw only accrued revenue, never a
// payer's unused prepaid balance. Payer can withdraw unused prepaid.
// PRIMARY PAYMENT OPENING (Mr. Redd): USDC on Polygon PoS, chain 137,
// native USDC 0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359, 6 decimals
// (1 USDC = 1_000_000 units = $1.00 quote unit). Constructor enforces
// chain + token + decimals and fails closed on any mismatch — verify
// token/chain/symbol/decimals on-chain again before any future deploy.
// Stripe is an off-chain disabled placeholder until credentials exist
// (env names only, see .env.example / docs/PAYMENTS.md); PayPal/Google
// Pay are later options. No fiat rail touches this contract.
// Fee-on-transfer / rebasing tokens are NOT supported; constructor pins
// Polygon USDC and deposit credits before transfer (CEI).
pragma solidity ^0.8.24;

interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
    function decimals() external view returns (uint8);
}

contract BavibDebitLedger {
    // $0.45/GB/year = 450 micro-USD per MB (milli-GB).
    uint256 public constant PRICE_MICRO_PER_MILLI_GB_YEAR = 450;
    uint256 public constant MINIMUM_ANNUAL_MICRO_USD = 10_000;
    uint256 public constant POLYGON_CHAIN_ID = 137;
    address public constant USDC_POLYGON =
        0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359;
    uint8 public constant USDC_DECIMALS = 6;

    IERC20 public immutable token;
    address public owner;
    address public pendingOwner;
    address public treasury;
    bool public paused;
    uint256 public accruedRevenue; // debited, not yet withdrawn by treasury
    uint256 private _lock;

    struct Mandate {
        uint256 maxPerDebit; // micro-USD
        uint256 maxTotal;    // micro-USD over mandate life
        uint256 spent;
        uint64 expiry;       // unix seconds; debit requires block.timestamp < expiry
        bool active;
    }

    mapping(address => uint256) public prepaid; // payer => micro-USD
    mapping(address => Mandate) public mandates;
    mapping(address => mapping(bytes32 => bool)) public usedInvoice; // scoped per payer
    mapping(address => mapping(bytes32 => bool)) public usedPayment; // scoped per payer

    event Deposited(address indexed payer, bytes32 indexed paymentId, uint256 amount, uint256 balance);
    event Withdrawn(address indexed payer, uint256 amount, uint256 balance);
    event MandateSet(address indexed payer, uint256 maxPerDebit, uint256 maxTotal, uint64 expiry);
    event MandateRevoked(address indexed payer, uint256 spent);
    event Debited(address indexed payer, bytes32 indexed invoiceId, uint256 milliGb, uint256 amount, uint256 balance, uint256 mandateSpent);
    event RevenueWithdrawn(address indexed treasury, uint256 amount);
    event Paused(bool paused);
    event TreasurySet(address indexed treasury);

    error NotOwner();
    error IsPaused();
    error ZeroAmount();
    error ZeroAddress();
    error InsufficientPrepaid(uint256 have, uint256 need);
    error NoMandate();
    error MandateExpired();
    error OverPerDebitCap(uint256 amount, uint256 cap);
    error OverTotalCap(uint256 amount, uint256 remaining);
    error DuplicateInvoice(bytes32 invoiceId);
    error TransferFailed();
    error ReceivedMismatch(uint256 expected, uint256 received);
    error Reentrant();
    error NothingAccrued();
    error WrongChain(uint256 chainId);
    error WrongToken(address token);
    error WrongDecimals(uint8 decimals);
    error DuplicatePayment(bytes32 paymentId);

    modifier onlyOwner() {
        if (msg.sender != owner) revert NotOwner();
        _;
    }
    modifier notPaused() {
        if (paused) revert IsPaused();
        _;
    }
    modifier nonReentrant() {
        if (_lock != 0) revert Reentrant();
        _lock = 1;
        _;
        _lock = 0;
    }

    constructor(address token_, address treasury_) {
        if (token_ == address(0) || treasury_ == address(0)) revert ZeroAddress();
        // Fail closed: Polygon USDC only. Re-verify before any deploy.
        if (block.chainid != POLYGON_CHAIN_ID) revert WrongChain(block.chainid);
        if (token_ != USDC_POLYGON) revert WrongToken(token_);
        uint8 dec = IERC20(token_).decimals();
        if (dec != USDC_DECIMALS) revert WrongDecimals(dec);
        token = IERC20(token_);
        treasury = treasury_;
        owner = msg.sender;
    }

    /// Annual storage quote in micro-USD. Input is rounded-up MB (milli-GB).
    function quoteAnnualMicro(uint256 milliGb) public pure returns (uint256) {
        if (milliGb == 0) return 0;
        uint256 q = milliGb * PRICE_MICRO_PER_MILLI_GB_YEAR;
        return q < MINIMUM_ANNUAL_MICRO_USD ? MINIMUM_ANNUAL_MICRO_USD : q;
    }

    /// Payer tops up prepaid USDC balance. Requires prior ERC-20
    /// approval (bounded approval recommended; never unlimited).
    /// paymentId is a unique idempotency key: a retried/duplicated
    /// deposit can never credit twice (duplicate/race guard).
    function deposit(bytes32 paymentId, uint256 amount)
        external notPaused nonReentrant
    {
        if (paymentId == bytes32(0)) revert ZeroAddress();
        if (usedPayment[msg.sender][paymentId]) revert DuplicatePayment(paymentId);
        if (amount == 0) revert ZeroAmount();
        usedPayment[msg.sender][paymentId] = true; // effect before external call
        uint256 newBal = prepaid[msg.sender] + amount; prepaid[msg.sender] = newBal; emit Deposited(msg.sender, paymentId, amount, newBal);
        if (!token.transferFrom(msg.sender, address(this), amount)) revert TransferFailed();
        // No balance-delta read after the call (reentrancy-balance): token is
        // constructor-pinned Polygon USDC, not fee-on-transfer/rebasing.
        // credited before transfer above (CEI)
        // Deposited emitted before transfer (CEI).
    }

    /// Payer withdraws unused prepaid. Allowed while paused: pause stops
    /// debits, it must not trap payer funds.
    function withdrawPrepaid(uint256 amount) external nonReentrant {
        if (amount == 0) revert ZeroAmount();
        uint256 bal = prepaid[msg.sender];
        if (bal < amount) revert InsufficientPrepaid(bal, amount);
        uint256 newBal = bal - amount; prepaid[msg.sender] = newBal; emit Withdrawn(msg.sender, amount, newBal);
        if (!token.transfer(msg.sender, amount)) revert TransferFailed();
        // Withdrawn emitted before transfer (CEI).
    }

    /// Payer creates/replaces own mandate. Replacing resets spent only
    /// by payer's own act; operator cannot widen a mandate.
    function setMandate(uint256 maxPerDebit, uint256 maxTotal, uint64 expiry) external {
        if (maxPerDebit == 0 || maxTotal < maxPerDebit) revert ZeroAmount();
        if (expiry <= block.timestamp) revert MandateExpired();
        Mandate storage old = mandates[msg.sender];
        uint256 spent = old.active ? old.spent : 0; // replace never resets spent
        if (spent > maxTotal) revert OverTotalCap(spent, maxTotal);
        mandates[msg.sender] = Mandate(maxPerDebit, maxTotal, spent, expiry, true);
        emit MandateSet(msg.sender, maxPerDebit, maxTotal, expiry);
    }

    /// Revoke takes effect immediately for future debits. Past debits
    /// are not reversed by revocation (same as ACH/card/stablecoin).
    function revokeMandate() external {
        Mandate storage m = mandates[msg.sender];
        if (!m.active) revert NoMandate();
        m.active = false;
        emit MandateRevoked(msg.sender, m.spent);
    }

    /// Operator (owner) debits one year of storage for a payer, only
    /// inside the payer's mandate and prepaid balance. invoiceId is a
    /// unique idempotency key: the same invoice can never debit twice.
    function debitStorage(address payer, uint256 milliGb, bytes32 invoiceId)
        external onlyOwner notPaused nonReentrant returns (uint256 amount)
    {
        if (payer == address(0) || invoiceId == bytes32(0)) revert ZeroAddress();
        if (usedInvoice[payer][invoiceId]) revert DuplicateInvoice(invoiceId);
        amount = quoteAnnualMicro(milliGb);
        if (amount == 0) revert ZeroAmount(); // free tier needs no debit
        Mandate storage m = mandates[payer];
        if (!m.active) revert NoMandate();
        if (block.timestamp >= m.expiry) revert MandateExpired();
        if (amount > m.maxPerDebit) revert OverPerDebitCap(amount, m.maxPerDebit);
        uint256 remaining = m.maxTotal - m.spent;
        if (amount > remaining) revert OverTotalCap(amount, remaining);
        uint256 bal = prepaid[payer];
        if (bal < amount) revert InsufficientPrepaid(bal, amount);
        // Effects before any external call; this function makes none.
        usedInvoice[payer][invoiceId] = true;
        m.spent += amount;
        prepaid[payer] = bal - amount;
        accruedRevenue += amount;
        emit Debited(payer, invoiceId, milliGb, amount, prepaid[payer], m.spent);
    }

    /// Treasury withdraws accrued revenue only — never prepaid balances.
    function withdrawRevenue() external onlyOwner nonReentrant {
        uint256 amount = accruedRevenue;
        if (amount == 0) revert NothingAccrued();
        accruedRevenue = 0; emit RevenueWithdrawn(treasury, amount);
        if (!token.transfer(treasury, amount)) revert TransferFailed();
        // RevenueWithdrawn emitted before transfer (CEI).
    }

    function setPaused(bool paused_) external onlyOwner {
        paused = paused_;
        emit Paused(paused_);
    }

    event OwnerTransferProposed(address indexed pendingOwner);
    function proposeOwner(address next) external onlyOwner {
        if (next == address(0)) revert ZeroAddress();
        pendingOwner = next; emit OwnerTransferProposed(next);
    }
    function acceptOwner() external {
        if (msg.sender != pendingOwner) revert NotOwner();
        owner = pendingOwner; pendingOwner = address(0);
    }
    function setTreasury(address treasury_) external onlyOwner {
        if (treasury_ == address(0)) revert ZeroAddress();
        treasury = treasury_;
        emit TreasurySet(treasury_);
    }
}
