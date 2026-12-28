// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.24;

/// NOT_DEPLOYED. BAV Information Bank space governor: provider-independent price scale.
/// $0.45/GB/year, rounded up to MB with the ruling's $0.01 minimum.
/// Non-custodial: governs space accounting only, never content or keys.
interface IERC20 {
    function transferFrom(address, address, uint256) external returns (bool);
}

contract BavSpaceGovernor {
    uint256 public constant BYTES_PER_MB = 1_000_000;
    uint256 public constant MB_PER_GB = 1_000;
    uint256 public constant PRICE_MICRO_USD_PER_MB_YEAR = 450;
    uint256 public constant MINIMUM_ANNUAL_MICRO_USD = 10_000;
    uint256 public constant YEAR_SECONDS = 365 days;

    address public immutable owner;
    address public immutable treasury;
    IERC20 public immutable usdc;

    struct Account {
        uint256 bytesStored;
        uint256 creditUsdc;
        uint256 lastCharged;
    }

    mapping(address => Account) public accounts;
    event Deposited(address indexed account, uint256 usdc);
    event Charged(address indexed account, uint256 usdc, uint256 bytesStored);
    event BytesSet(address indexed account, uint256 bytesStored);

    constructor(address usdc_, address treasury_) {
        require(usdc_ != address(0) && treasury_ != address(0), "zero address");
        owner = msg.sender;
        usdc = IERC20(usdc_);
        treasury = treasury_;
    }

    function annualCharge(uint256 bytesStored) public pure returns (uint256) {
        if (bytesStored == 0) return 0;
        uint256 billableMb = (bytesStored + BYTES_PER_MB - 1) / BYTES_PER_MB; // Triage: ceil-to-MB is the exact pricing rule. documented in docs/SLITHER_TRIAGE.md
        // slither-disable-next-line divide-before-multiply
        uint256 due = billableMb * PRICE_MICRO_USD_PER_MB_YEAR;
        return due < MINIMUM_ANNUAL_MICRO_USD
            ? MINIMUM_ANNUAL_MICRO_USD
            : due;
    }

    function deposit(uint256 amount) external {
        Account storage account = accounts[msg.sender]; account.creditUsdc += amount; if (account.lastCharged == 0) account.lastCharged = block.timestamp; emit Deposited(msg.sender, amount); require(usdc.transferFrom(msg.sender, treasury, amount), "pay");
        // credit applied before transferFrom above (CEI)
        // (see above)
        // (see above)
        // Deposited emitted before transferFrom above.
    }

    function setBytes(address account, uint256 bytesStored) external {
        require(msg.sender == owner, "owner");
        accounts[account].bytesStored = bytesStored;
        emit BytesSet(account, bytesStored);
    }

    function charge(address account) external {
        Account storage stored = accounts[account];
        require(block.timestamp >= stored.lastCharged + YEAR_SECONDS, "early");
        uint256 due = annualCharge(stored.bytesStored);
        require(stored.creditUsdc >= due, "credit exhausted");
        stored.creditUsdc -= due;
        stored.lastCharged = block.timestamp;
        emit Charged(account, due, stored.bytesStored);
    }

    function uploadsAllowed(address account) external view returns (bool) {
        Account storage stored = accounts[account];
        if (stored.bytesStored == 0) return true;
        if (
            stored.lastCharged == 0
                || block.timestamp >= stored.lastCharged + YEAR_SECONDS
        ) return false;
        return stored.creditUsdc >= annualCharge(stored.bytesStored);
    }
}
