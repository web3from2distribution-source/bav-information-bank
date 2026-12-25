// SPDX-License-Identifier: LicenseRef-Proprietary
// Copyright (c) 2026 Arshad Khalil Redd / DBPrecept. All rights reserved.
// Proprietary. See LICENSE. Public for scrutiny only; no deployment/use
// without written permission.
//
// BAV Information Bank — minimal debit ledger (reference only).
// UNAUDITED. NOT DEPLOYED. NO REAL MONEY. Do not deploy as-is.
//
// What it does: prepaid balance + bounded debit mandate + storage debit
// at $0.15/GB/month, first GB free (triple the $0.05 base). The blockchain
// ledger records mandates, debits, and balances diligently; it cannot pull
// from a bank account or card. Fiat debit (ACH/card) happens off-chain
// through a licensed processor/bank, which may credit prepaid balance
// only after settlement. See docs/DEBIT-PAYMENTS.md.
//
// Bounded authority: a debit is valid only inside a payer-created mandate
// (per-debit cap, total cap, expiry, revocable). No mandate, no debit.
// Owner can pause debits and withdraw only accrued revenue, never a
// payer's unused prepaid balance. Payer can withdraw unused prepaid.
// Token assumed standard ERC-20, 6 decimals (USD stablecoin units =
// micro-USD). Fee-on-transfer / rebasing tokens are NOT supported;
// deposit checks received amount and reverts on mismatch.
pragma solidity ^0.8.24;

interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

contract BavibDebitLedger {
    // $0.15/GB/month = 150_000 micro-USD per GB = 150 per milli-GB.
    uint256 public constant PRICE_MICRO_PER_MILLI_GB = 150;
    uint256 public constant FREE_MILLI_GB = 1_000;

    IERC20 public immutable token;
    address public owner;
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
    mapping(bytes32 => bool) public usedInvoice; // duplicate-debit guard

    event Deposited(address indexed payer, uint256 amount, uint256 balance);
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
        token = IERC20(token_);
        treasury = treasury_;
        owner = msg.sender;
    }

    /// Monthly storage quote in micro-USD. First GB free.
    function quoteMonthlyMicro(uint256 milliGb) public pure returns (uint256) {
        if (milliGb <= FREE_MILLI_GB) return 0;
        return (milliGb - FREE_MILLI_GB) * PRICE_MICRO_PER_MILLI_GB;
    }

    /// Payer tops up prepaid balance. Requires prior ERC-20 approval
    /// (bounded approval recommended; never unlimited).
    function deposit(uint256 amount) external notPaused nonReentrant {
        if (amount == 0) revert ZeroAmount();
        uint256 before = token.balanceOf(address(this));
        if (!token.transferFrom(msg.sender, address(this), amount)) revert TransferFailed();
        uint256 received = token.balanceOf(address(this)) - before;
        if (received != amount) revert ReceivedMismatch(amount, received);
        prepaid[msg.sender] += amount;
        emit Deposited(msg.sender, amount, prepaid[msg.sender]);
    }

    /// Payer withdraws unused prepaid. Allowed while paused: pause stops
    /// debits, it must not trap payer funds.
    function withdrawPrepaid(uint256 amount) external nonReentrant {
        if (amount == 0) revert ZeroAmount();
        uint256 bal = prepaid[msg.sender];
        if (bal < amount) revert InsufficientPrepaid(bal, amount);
        prepaid[msg.sender] = bal - amount;
        if (!token.transfer(msg.sender, amount)) revert TransferFailed();
        emit Withdrawn(msg.sender, amount, prepaid[msg.sender]);
    }

    /// Payer creates/replaces own mandate. Replacing resets spent only
    /// by payer's own act; operator cannot widen a mandate.
    function setMandate(uint256 maxPerDebit, uint256 maxTotal, uint64 expiry) external {
        if (maxPerDebit == 0 || maxTotal < maxPerDebit) revert ZeroAmount();
        if (expiry <= block.timestamp) revert MandateExpired();
        mandates[msg.sender] = Mandate(maxPerDebit, maxTotal, 0, expiry, true);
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

    /// Operator (owner) debits one month of storage for a payer, only
    /// inside the payer's mandate and prepaid balance. invoiceId is a
    /// unique idempotency key: the same invoice can never debit twice.
    function debitStorage(address payer, uint256 milliGb, bytes32 invoiceId)
        external onlyOwner notPaused nonReentrant returns (uint256 amount)
    {
        if (payer == address(0) || invoiceId == bytes32(0)) revert ZeroAddress();
        if (usedInvoice[invoiceId]) revert DuplicateInvoice(invoiceId);
        amount = quoteMonthlyMicro(milliGb);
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
        usedInvoice[invoiceId] = true;
        m.spent += amount;
        prepaid[payer] = bal - amount;
        accruedRevenue += amount;
        emit Debited(payer, invoiceId, milliGb, amount, prepaid[payer], m.spent);
    }

    /// Treasury withdraws accrued revenue only — never prepaid balances.
    function withdrawRevenue() external onlyOwner nonReentrant {
        uint256 amount = accruedRevenue;
        if (amount == 0) revert NothingAccrued();
        accruedRevenue = 0;
        if (!token.transfer(treasury, amount)) revert TransferFailed();
        emit RevenueWithdrawn(treasury, amount);
    }

    function setPaused(bool paused_) external onlyOwner {
        paused = paused_;
        emit Paused(paused_);
    }

    function setTreasury(address treasury_) external onlyOwner {
        if (treasury_ == address(0)) revert ZeroAddress();
        treasury = treasury_;
        emit TreasurySet(treasury_);
    }
}
