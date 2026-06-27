"""
Deploy BulkSender contract
"""
import os
import json
import logging
from web3 import Web3
from eth_account import Account
from solcx import compile_source, install_solc

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("deploy")

RPC_URL = "https://bsc-dataseed1.binance.org"
DEV_ADDRESS = "0x6A3404e7fdeE519AaaB364E1C27Db07aa99Ec922"
PRIVATE_KEY = ***"TRADER_PRIVATE_KEY", "")

CONTRACT_SRC = """
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

interface IERC20 {
    function transfer(address recipient, uint256 amount) external returns (bool);
    function transferFrom(address sender, address recipient, uint256 amount) external returns (bool);
}

contract BulkSender {
    address public owner;
    address public devAddress;
    uint256 public constant DEV_FEE_BPS = 50;
    uint256 public constant MAX_BPS = 10000;
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }
    
    constructor(address _devAddress) {
        owner = msg.sender;
        devAddress = _devAddress;
    }
    
    receive() external payable {}
    
    function multiSendBNB(address[] calldata recipients, uint256[] calldata amounts) external payable {
        require(recipients.length == amounts.length, "Length mismatch");
        require(recipients.length > 0, "Empty arrays");
        uint256 total;
        for (uint i; i < amounts.length; i++) {
            total += amounts[i];
        }
        uint256 devFee = (total * DEV_FEE_BPS) / MAX_BPS;
        require(msg.value >= total + devFee, "Insufficient BNB");
        if (devFee > 0) {
            (bool sent,) = devAddress.call{value: devFee}("");
            require(sent, "Dev fee failed");
        }
        for (uint i; i < recipients.length; i++) {
            (bool sent,) = recipients[i].call{value: amounts[i]}("");
            require(sent, "Transfer failed");
        }
        uint256 excess = msg.value - total - devFee;
        if (excess > 0) {
            (bool sent,) = msg.sender.call{value: excess}("");
            require(sent, "Refund failed");
        }
    }
    
    function multiSendToken(address token, address[] calldata recipients, uint256[] calldata amounts) external {
        require(recipients.length == amounts.length, "Length mismatch");
        require(recipients.length > 0, "Empty arrays");
        uint256 total;
        for (uint i; i < amounts.length; i++) {
            total += amounts[i];
        }
        uint256 devFee = (total * DEV_FEE_BPS) / MAX_BPS;
        uint256 needed = total + devFee;
        require(IERC20(token).transferFrom(msg.sender, address(this), needed), "TransferFrom failed");
        if (devFee > 0) {
            require(IERC20(token).transfer(devAddress, devFee), "Dev fee failed");
        }
        for (uint i; i < recipients.length; i++) {
            require(IERC20(token).transfer(recipients[i], amounts[i]), "Transfer failed");
        }
    }
    
    function withdrawBNB() external onlyOwner {
        (bool sent,) = owner.call{value: address(this).balance}("");
        require(sent, "Withdraw failed");
    }
}
"""


def deploy():
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    account = Account.from_key(PRIVATE_KEY)
    
    logger.info(f"Deploying BulkSender...")
    logger.info(f"  Deployer: {account.address}")
    logger.info(f"  Dev fee address: {DEV_ADDRESS}")
    
    install_solc("0.8.19")
    compiled = compile_source(CONTRACT_SRC, output_values=["abi", "bin"])
    _, data = compiled.popitem()
    
    contract = w3.eth.contract(abi=data["abi"], bytecode=data["bin"])
    
    tx = contract.constructor(Web3.to_checksum_address(DEV_ADDRESS)).build_transaction({
        'from': account.address,
        'gas': 1500000,
        'gasPrice': w3.to_wei(3, 'gwei'),
        'nonce': w3.eth.get_transaction_count(account.address),
    })
    
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
    logger.info(f"  Deploy TX: {tx_hash.hex()}")
    
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
    if receipt['status'] == 1:
        addr = receipt['contractAddress']
        logger.info(f"✅ BulkSender deployed at: {addr}")
        with open("deployed.json", "w") as f:
            json.dump({"address": addr, "abi": data["abi"]}, f, indent=2)
        return addr
    else:
        logger.error("❌ Deployment failed")


if __name__ == "__main__":
    deploy()
