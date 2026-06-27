# BSC Multi-Sender / Airdrop Tool

Send BNB or tokens to hundreds of addresses in one transaction. Perfect for airdrops, payroll, or bulk distributions.

**Dev Fee:** 0.5% on total amount — hardcoded in the contract, sent automatically.

## Features

- ✅ Send BNB or any BEP-20 token in bulk
- ✅ Up to 500 recipients per transaction
- ✅ CSV-based input — easy to prepare
- ✅ 0.5% dev fee (hardcoded, non-bypassable)
- ✅ Automatic allowance handling for tokens
- ✅ Refunds excess BNB automatically

## Quick Start

```bash
pip install web3 eth-account python-dotenv
```

### 1. Deploy Contract

```bash
cd deploy
set TRADER_PRIVATE_KEY=***
python deploy.py
```

### 2. Send BNB

Create `recipients.csv`:
```csv
address,amount
0x742d35Cc6634C0532925a3b844Bc454e4438f44e,0.01
0xAb5801a7D398351b8bE11C439e05C5B3259aeC9B,0.02
0x...your list continues,0.005
```

Run:
```bash
python send.py bnb recipients.csv
```

### 3. Send Tokens

```bash
python send.py token 0xTOKEN_ADDRESS recipients.csv
```

## Dev Fee Address

`0x6A3404e7fdeE519AaaB364E1C27Db07aa99Ec922`

0.5% on every distribution — hardcoded in the Solidity contract. Cannot be removed or bypassed.

## Support

If you find this useful, consider supporting the project:

- 🌿 **Grass** — Earn passive income by sharing unused bandwidth: [Register here](https://app.grass.io/register?referralCode=WeMGAjVJGpVUO5U)

## Requirements

- Python 3.10+
- BNB for gas fees
- Node.js 18+ (for contract compilation)

## License

MIT
