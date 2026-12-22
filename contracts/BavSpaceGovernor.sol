// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.24;
/// BAV Information Bank space governor: provider-independent price scale.
/// First GB free, then $0.05/GB/month prepaid storage permit, drawn monthly.
/// Non-custodial: governs space accounting only, never content or keys.
interface IERC20{function transferFrom(address,address,uint256)external returns(bool);}
contract BavSpaceGovernor{
 address public immutable owner; address public immutable treasury; IERC20 public immutable usdc;
 uint256 public constant FREE_BYTES=1_000_000_000;
 uint256 public constant PRICE_PER_GB_MONTH=50_000; // $0.05, 6dp
 struct Account{uint256 bytesStored;uint256 creditUsdc;uint256 lastCharged;}
 mapping(address=>Account) public accounts;
 event Deposited(address indexed a,uint256 usdc); event Charged(address indexed a,uint256 usdc,uint256 bytesStored);
 event BytesSet(address indexed a,uint256 bytesStored);
 constructor(address _usdc,address _treasury){owner=msg.sender;usdc=IERC20(_usdc);treasury=_treasury;}
 function monthlyCharge(uint256 b)public pure returns(uint256){
  if(b<=FREE_BYTES)return 0; uint256 gb=(b-FREE_BYTES+999_999_999)/1_000_000_000;
  return gb*PRICE_PER_GB_MONTH;}
 function deposit(uint256 amt)external{require(usdc.transferFrom(msg.sender,treasury,amt),"pay");
  accounts[msg.sender].creditUsdc+=amt; if(accounts[msg.sender].lastCharged==0)accounts[msg.sender].lastCharged=block.timestamp;
  emit Deposited(msg.sender,amt);}
 function setBytes(address a,uint256 b)external{require(msg.sender==owner,"owner");
  accounts[a].bytesStored=b; emit BytesSet(a,b);}
 function charge(address a)external{Account storage ac=accounts[a];
  require(block.timestamp>=ac.lastCharged+30 days,"early");
  uint256 due=monthlyCharge(ac.bytesStored);
  require(ac.creditUsdc>=due,"credit exhausted: uploads stop, grace, never delete without warning");
  ac.creditUsdc-=due; ac.lastCharged=block.timestamp; emit Charged(a,due,ac.bytesStored);}
 function uploadsAllowed(address a)external view returns(bool){
  return accounts[a].creditUsdc>=monthlyCharge(accounts[a].bytesStored);}
}
