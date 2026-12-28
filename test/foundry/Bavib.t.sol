// SPDX-License-Identifier: LicenseRef-Proprietary
pragma solidity ^0.8.24;
import {BavSpaceGovernor} from "../../contracts/BavSpaceGovernor.sol";
import {BavibDebitLedger} from "../../contracts/BavibDebitLedger.sol";
import {BavibRecoveryRegistry} from "../../contracts/BavibRecoveryRegistry.sol";
interface Vm { function chainId(uint256) external; function etch(address, bytes calldata) external; function prank(address) external; function warp(uint256) external; }
contract MockUsdc {
    uint8 public constant decimals = 6;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    function mint(address to, uint256 amount) external { balanceOf[to] += amount; }
    function approve(address spender, uint256 amount) external returns (bool) { allowance[msg.sender][spender] = amount; return true; }
    function transfer(address to, uint256 amount) external returns (bool) { balanceOf[msg.sender] -= amount; balanceOf[to] += amount; return true; }
    function transferFrom(address from, address to, uint256 amount) external returns (bool) { allowance[from][msg.sender] -= amount; balanceOf[from] -= amount; balanceOf[to] += amount; return true; }
}
contract BavibTest {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    address constant POLYGON_USDC = 0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359;
    address user = address(0xB0B);
    address treasury = address(0x7EA5);
    function eq(uint256 a, uint256 b, string memory m) internal pure { require(a == b, m); }
    function testGovernorQuoteAndDeposit() public {
        MockUsdc usdc = new MockUsdc();
        BavSpaceGovernor gov = new BavSpaceGovernor(address(usdc), treasury);
        eq(gov.annualChargeMicroUsd(0), 0, "zero");
        eq(gov.annualChargeMicroUsd(1), 10_000, "minimum");
        eq(gov.annualChargeMicroUsd(1_000_000_000), 450_000, "1GB");
        usdc.mint(user, 100_000);
        vm.prank(user); usdc.approve(address(gov), 50_000);
        vm.prank(user); gov.deposit(50_000);
        eq(usdc.balanceOf(treasury), 50_000, "treasury");
        (uint256 credit,,) = gov.accounts(user);
        eq(credit, 50_000, "credit");
    }
    function testLedgerDepositWithdraw() public {
        vm.chainId(137);
        MockUsdc impl = new MockUsdc();
        vm.etch(POLYGON_USDC, address(impl).code);
        MockUsdc usdc = MockUsdc(POLYGON_USDC);
        BavibDebitLedger ledger = new BavibDebitLedger(POLYGON_USDC, treasury);
        usdc.mint(user, 100_000);
        vm.prank(user); usdc.approve(address(ledger), 60_000);
        vm.prank(user); ledger.deposit(bytes32(uint256(1)), 60_000);
        eq(ledger.prepaid(user), 60_000, "prepaid");
        eq(usdc.balanceOf(address(ledger)), 60_000, "held");
        vm.prank(user); ledger.withdrawPrepaid(25_000);
        eq(ledger.prepaid(user), 35_000, "prepaid after");
        eq(usdc.balanceOf(user), 65_000, "user after");
    }
    function testRecoveryQuoteAndExecute() public {
        BavibRecoveryRegistry reg = new BavibRecoveryRegistry(100, 60);
        eq(reg.quoteAnnualMicro(0), 0, "zero");
        eq(reg.quoteAnnualMicro(1), 10_000, "minimum");
        eq(reg.quoteAnnualMicro(1000), 450_000, "1GB");
        bytes32[] memory slots = new bytes32[](7);
        for (uint256 i = 0; i < 7; i++) {
            slots[i] = bytes32(i + 1);
            reg.enroll(slots[i], bytes32(i + 101), 10, BavibRecoveryRegistry.Family(i % 4), i == 0, i == 1);
        }
        reg.propose(bytes32(uint256(999)), slots);
        vm.warp(block.timestamp + 61);
        reg.execute(bytes32(uint256(999)));
        eq(reg.liveEnrollments(), 0, "cleared");
    }
}
