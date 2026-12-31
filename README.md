# ratelimitlab

Three rate limiters, the same traffic, measured. Standard library only, no clock, no threads, no sleeps: every request carries its own timestamp, so the numbers repeat exactly.

The limit is 10 requests per second throughout.

| limiter | how it decides |
| --- | --- |
| `FixedWindow` | counts requests in wall-clock seconds, resets the count when the second changes |
| `SlidingLog` | keeps the timestamp of every allowed request, rejects when the trailing second is full |
| `TokenBucket` | holds up to `capacity` tokens, refills at `rate` per second, allows a burst up to the capacity |

## Results

`python3 measure_limits.py` writes `results.json` and prints this. Every row is 10/s.

### Steady 12 per second for 60 seconds (720 requests)

| limiter | allowed | rejected | busiest 1s | memory |
| --- | --- | --- | --- | --- |
| fixed_window | 600 | 120 | 11 | 1 |
| sliding_log | 600 | 120 | 11 | 10 |
| token_bucket | 609 | 111 | 13 | 1 |

### A full window at the end of each second, a full window at the start of the next (600 requests)

| limiter | allowed | rejected | busiest 1s | memory |
| --- | --- | --- | --- | --- |
| fixed_window | 310 | 290 | **20** | 1 |
| sliding_log | 300 | 300 | 11 | 10 |
| token_bucket | 301 | 299 | 12 | 1 |

### One burst of 100, then 1 per second for a minute (160 requests)

| limiter | allowed | rejected | busiest 1s | memory |
| --- | --- | --- | --- | --- |
| fixed_window | 70 | 90 | 10 | 1 |
| sliding_log | 70 | 90 | 10 | 10 |
| token_bucket | 70 | 90 | 10 | 1 |

### A client at 20 per second for 30 seconds (600 requests)

| limiter | allowed | rejected | busiest 1s | memory |
| --- | --- | --- | --- | --- |
| fixed_window | 300 | 300 | 11 | 1 |
| sliding_log | 300 | 300 | 11 | 10 |
| token_bucket | 309 | 291 | 19 | 1 |

## What the numbers say

The fixed window is not a rate limit at the boundary. A client that sends a full window at 0.9s and another at 1.0s gets 20 requests through a 10 per second limit, and it does this every second it chooses to. That is the whole reason the pattern survives in codebases: it is cheap, and the leak only shows under a client that watches the clock.

The sliding log holds the boundary to 11, and the 11 is the tolerance, not the design: traffic that arrives exactly at the limit lands on the boundary, so the comparison allows a nanosecond of slack rather than rejecting the last legal request of a second. Without that slack, a client sending exactly 10 per second gets one rejected in five, which is a worse failure than the one it fixes.

The token bucket is the only one with a knob. Its busiest second is 19 at a 10 per second limit, because the capacity is a deliberate burst, and it allows 609 of 720 under steady overload instead of 600: it hands back the tokens it saved while the client was quiet. Whether that is correct depends on what the limit is protecting. For a shared database, the burst is the thing that hurts. For a paid API where the bill is monthly, the burst is free and the saved rejections are worth having.

Memory is the other half of the trade. The sliding log holds one timestamp per request in the trailing second, so its cost grows with the limit: 10 here, 10,000 at 10,000 per second, per client. The other two hold one number.

## Files

- `ratelimitlab.py`: the three limiters, plus `run`, `allowed_timestamps` and `worst_window`
- `test_ratelimitlab.py`: 14 tests, including the boundary leak and the tolerance
- `measure_limits.py`: the four scenarios above, writes `results.json`
- `results.json`: the output

## Run it

```
python3 -m unittest -v test_ratelimitlab
python3 measure_limits.py
```
