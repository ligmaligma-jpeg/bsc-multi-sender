"""
BSC Multi-Sender / Airdrop Tool

Send BNB or tokens to hundreds of addresses in one transaction.
Uses BulkSender contract with 0.5% dev fee.

Usage:
    # Send BNB to multiple addresses
    python send.py bnb recipients.csv

    # Send tokens to multiple addresses
    python send.py token 0xTOKEN_ADDRESS recipients.csv

CSV format:
    address,amount
    0x123...,0.01
    0x456...,0.02

    For BNB: amount in BNB
    For tokens: amount in token units (will be converted using decimals)
"""
import csv
import sys
import json
import time
import os
from web3 import Web3
from eth_account import Account
from dotenv import load_dotenv

load_dotenv()

RPC_URL = "https://bsc-dataseed1.binance.org"
CHAIN_ID = 56

# BulkSender contract
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS", "")
PRIVATE_KEY = ***"")

BULK_SENDER_ABI = json.loads("""[
    {"inputs":[{"name":"_devAddress","type":"address"}],"stateMutability":"nonpayable","type":"constructor"},
    {"inputs":[{"name":"recipients","type":"address[]"},{"name":"amounts","type":"uint256[]"}],"name":"multiSendBNB","outputs":[],"stateMutability":"payable","type":"function"},
    {"inputs":[{"name":"token","type":"address"},{"name":"recipients","type":"address[]"},{"name":"amounts","type":"uint256[]"}],"name":"multiSendToken","outputs":[],"stateMutability":"nonpayable","type":"function"},
    {"inputs":[],"name":"withdrawBNB","outputs":[],"stateMutability":"nonpayable","type":"function"},
    {"inputs":[{"name":"token","type":"address"}],"name":"withdrawTokens","outputs":[],"stateMutability":"nonpayable","type":"function"}
]""")


def load_csv(path):
    """Load recipients from CSV file."""
    addresses = []
    amounts = []
    with open(path, 'r') as f:
        reader = csv.reader(f)
        next(reader, None)  # Skip header
        for row in reader:
            if len(row) >= 2 and row[0].strip():
                addresses.append(Web3.to_checksum_address(row[0].strip()))
                amounts.append(float(row[1].strip()))
    return addresses, amounts


def send_bnb(w3, contract, addresses, amounts_eth):
    """Send BNB to multiple addresses."""
    amounts_wei = [int(a * 1e18) for a in amounts_eth]
    total = sum(amounts_wei)
    dev_fee = total * 50 // 10000  # 0.5%
    required = total + dev_fee
    
    print(f"\n📤 Sending BNB to {len(addresses)} addresses")
    print(f"   Total to send: {total / 1e18:.6f} BNB")
    print(f"   Dev fee (0.5%): {dev_fee / 1e18:.6f} BNB")
    print(f"   Required: {required / 1e18:.6f} BNB")
    
    tx = contract.functions.multiSendBNB(addresses, amounts_wei).build_transaction({
        'from': w3.eth.account.from_key(PRIVATE_KEY).address,
        'value': required,
        'gas': 500000 + 21000 * len(addresses),
        'gasPrice': w3.to_wei(3, 'gwei'),
        'nonce': w3.eth.get_transaction_count(w3.eth.account.from_key(PRIVATE_KEY).address),
        'chainId': CHAIN_ID,
    })
    
    signed = w3.eth.account.from_key(PRIVATE_KEY).sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
    print(f"   TX: {tx_hash.hex()}")
    print(f"   Explorer: https://bscscan.com/tx/{tx_hash.hex()}")
    
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
    if receipt['status'] == 1:
        print(f"   ✅ Success! BNB sent to all addresses")
    else:
        print(f"   ❌ Failed")


def send_token(w3, contract, token_address, addresses, amounts_token):
    """Send tokens to multiple addresses."""
    # Get token decimals
    token_contract = w3.eth.contract(
        address=Web3.to_checksum_address(token_address),
        abi=[{"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"stateMutability":"view","type":"function"}]
    )
    try:
        decimals = token_contract.functions.decimals().call()
    except:
        decimals = 18
    
    amounts_raw = [int(a * (10 ** decimals)) for a in amounts_token]
    total = sum(amounts_raw)
    dev_fee = total * 50 // 10000
    total_needed = total + dev_fee
    
    account = w3.eth.account.from_key(PRIVATE_KEY)
    
    print(f"\n📤 Sending tokens to {len(addresses)} addresses")
    print(f"   Total to send: {total / (10**decimals):.4f} tokens")
    print(f"   Dev fee (0.5%): {dev_fee / (10**decimals):.4f} tokens")
    
    # Check allowance
    token_contract_full = w3.eth.contract(
        address=Web3.to_checksum_address(token_address),
        abi=[{"inputs":[{"name":"owner","type":"address"},{"name":"spender","type":"address"}],"name":"allowance","outputs":[{"name":"","type":"uint256"}],"stateMutability":"view","type":"function"},
             {"inputs":[{"name":"spender","type":"address"},{"name":"amount","type":"uint256"}],"name":"approve","outputs":[{"name":"","type":"bool"}],"stateMutability":"nonpayable","type":"function"}]
    )
    
    allowed = token_contract_full.functions.allowance(account.address, CONTRACT_ADDRESS).call()
    if allowed < total_needed:
        print(f"   ⚠️  Need to approve {total_needed / (10**decimals):.4f} tokens")
        approve_tx = token_contract_full.functions.approve(
            Web3.to_checksum_address(CONTRACT_ADDRESS), total_needed
        ).build_transaction({
            'from': account.address,
            'gas': 60000,
            'gasPrice': w3.to_wei(3, 'gwei'),
            'nonce': w3.eth.get_transaction_count(account.address),
            'chainId': CHAIN_ID,
        })
        signed = account.sign_transaction(approve_tx)
        tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
        print(f"   Approve TX: {tx_hash.hex()}")
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        if receipt['status'] != 1:
            print(f"   ❌ Approve failed")
            return
    
    tx = contract.functions.multiSendToken(
        Web3.to_checksum_address(token_address), addresses, amounts_raw
    ).build_transaction({
        'from': account.address,
        'gas': 500000 + 21000 * len(addresses),
        'gasPrice': w3.to_wei(3, 'gwei'),
        'nonce': w3.eth.get_transaction_count(account.address),
        'chainId': CHAIN_ID,
    })
    
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
    print(f"   TX: {tx_hash.hex()}")
    
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
    if receipt['status'] == 1:
        print(f"   ✅ Success! Tokens sent to all addresses")
    else:
        print(f"   ❌ Failed")


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return
    
    mode = sys.argv[1]
    csv_path = sys.argv[2]
    
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        return
    
    if not CONTRACT_ADDRESS:
        print("❌ Set CONTRACT_ADDRESS in .env")
        return
    
    if not PRIVATE_KEY:
        print("❌ Set PRIVATE_KEY in .env")
        return
    
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    contract = w3.eth.contract(
        address=Web3.to_checksum_address(CONTRACT_ADDRESS),
        abi=BULK_SENDER_ABI
    )
    
    addresses, amounts = load_csv(csv_path)
    print(f"📋 Loaded {len(addresses)} recipients")
    
    if mode == "bnb":
        send_bnb(w3, contract, addresses, amounts)
    elif mode == "token":
        if len(sys.argv) < 4:
            print("Usage: python send.py token <token_address> <csv_file>")
            return
        token_address = sys.argv[3]
        send_token(w3, contract, token_address, addresses, amounts)
    else:
        print(f"Unknown mode: {mode}")
        print("Use 'bnb' or 'token'")


if __name__ == "__main__":
    main()
