# Tidbyt ETH Gas

This Tidbyt app shows Etherscan’s slow, average, and fast gas price estimates for Ethereum mainnet. Each row gives the price per unit of gas in **gwei**. One gwei is one billionth of an ETH.

## Sample display

![Sample Tidbyt screen, top to bottom: turtle 8 gwei, thumbs-up 10 gwei, rocket 12 gwei.](img/sample-display.gif)

Pixlet rendered this preview with fixed example prices. Read it from top to bottom:

- **Turtle · slow** — 8 gwei per unit of gas.
- **Thumbs-up · average** — 10 gwei per unit of gas.
- **Rocket · fast** — 12 gwei per unit of gas.

At the middle row’s example price, a transaction using 21,000 units of gas would cost 210,000 gwei (0.00021 ETH) in fees.

## Preview live prices locally

With [Pixlet](https://github.com/tidbyt/pixlet) installed, set `ETHERSCAN_API_KEY` in your local copy of [eth_gas.star](eth_gas.star) to your [Etherscan API key](https://etherscan.io/myapikey). Keep the key out of commits.

```sh
pixlet serve eth_gas.star
```

Open <http://localhost:8080> to see the live display in your browser.
