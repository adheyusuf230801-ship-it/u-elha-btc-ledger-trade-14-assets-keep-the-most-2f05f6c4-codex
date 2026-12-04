# BTC Ledger strategy

This bot follows confirmed trends in ETH, SOL, and RAY. It uses no external
data, volume, randomness, clock, or filesystem access while running.

## Signals and entries

Each asset has EMAs of log close with spans 8 and 32 candles (2 and 8 hours).
They start at the first close. A candidate uptrend requires the fast EMA to
exceed the slow EMA by 0.006 log units (about 0.6%) and the close to exceed
the close four candles earlier by more than 0.3%. Both conditions must hold
on three consecutive candles, with at least eight observed candles before entry.
A candle rising more than 2.5% from the previous close resets confirmation.
These filters reduce entries on isolated spikes and small fee-consuming moves.
Missing candles reset signal history and its warmup.

An entry spends 30% of total equity. There is one position per asset and no
adding to existing positions, with at most two positions (including pending
buys) open at once. This leaves the third asset waiting when capital is in use.
Invested value plus reserved pending buys plus
the proposed spend cannot exceed 65% of equity at decision time. Price moves
can subsequently take exposure above that entry cap. Available cash must cover
all pending buy commitments. Another asset cannot be bought while any existing
position's marked value is more than 1% below its original spend, including
the effect of its entry fee.

## Exits and risk control

The bot requests a full exit when the fast EMA is below the slow EMA or the close
is at least 5% below the highest price observed since its entry fill. The
trailing peak starts at the entry open and then uses closes. Every exit sells 100% of total equity under
the protocol's sizing convention, which liquidates the asset's whole position.
After a sell fills, that asset waits thirty-two candles (eight hours) before reentry
and must establish confirmation again.

If simulated equity falls more than 1.5% below its risk episode's peak, a global
brake requests exits as each asset's input arrives and prevents new buys.
It remains active for at least eight candles (two hours), until all positions
and pending orders clear and an asset has three consecutive confirmed trend
candles. Rearming starts a new risk episode with the then-current equity as
its peak; the lifetime equity peak is separately retained. This permits
recovery after a loss without allowing immediate reentry into the same decline.
The brake is a trading rule, not a guarantee of maximum drawdown: next-open
execution, gaps, and fees can cause larger losses.

## Ledger and execution

Cash is integer pBTC and quantities are integer trillionths of an asset.
The ledger applies the specified integer floors and 0.3% fee in their stated
order. A decision freezes its spend or sell quantity using current equity.
Pending buys reserve cash, while that cash still counts in equity. A pending
order settles only at its asset's next candle open exactly 900,000 milliseconds
later; if that candle is skipped, it is discarded. Unfilled final decisions
are left pending and never synthetically filled.

Equity uses each asset's latest available close, including the current input
line after its fill. Because future opens and closes of other assets have not
yet arrived, their marks remain at their most recently observed values. Risk
checks run on every input line. Final engine liquidation is left to the engine.
The bot cannot know which input is last until EOF.

Price comparisons, position valuation, order sizing, reservations, fees, and
stops use integer arithmetic. Only EMA calculations use deterministic Python
floating-point logarithms. Input order and all parameters are fixed; identical
inputs on the same machine produce identical outputs. Each input line gets
one flushed JSON response; invalid lines receive hold without diagnostics.

## Practice revision v4

The previous v3 earned 0.97978 BTC after 22 trades: fees consumed 0.01972 BTC.
A local fill trace showed that RAY supplied the largest positive net contribution,
so all three assets remain eligible. v4 raises the EMA gap from 0.002 to 0.006,
requires three confirmations instead of two, widens the trailing stop from 3%
to 5%, and extends the cooldown from twelve to thirty-two candles. It removes
the two-candle 1.2% reversal exit, allowing trends to survive short pullbacks.
The EMA crossover exit and portfolio drawdown brake still apply.

Two independent kit grade-local invocations on unchanged v4 files produced
byte-identical output: score 1.020489998963 BTC, final 1.033706554461 BTC,
worst drawdown 1.2785% (reported ppm, floored), six filled trades (ETH 1,
SOL 0, RAY 5), zero rejected decisions, and fees 0.007278582319 BTC.
Both invocations also passed the kit's internal double execution and L1 regrade.
These are practice-window results; the unseen final window may behave differently.

The strategy deliberately holds cash when no qualifying trend exists. Thus a
market with no qualifying entry can fail the bounty's minimum filled-trade
requirement. The runtime remains pure Python standard library and reads only
its stdin feed. It uses no date-specific decisions or practice-data lookup.
