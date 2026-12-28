# Making cases cheaper, December 2026

**nod** is the AI agent that writes our cases. It reaches its AI model through **the bridge**, a small program of ours. **The solver** is a second AI model that solves each draft without seeing the answer. If it cannot, the draft is unfair and nod repairs it.

nod writes a new case for about 58 cents for each playable one, counting its AI calls, failed attempts included. That was too much. This is how we found out where the money went, what we are changing, and what we do not know yet.

**In short:** we suspected the retries. The larger leak was that every call paid the full price for text nod had sent a moment before. Turning on the cache should save 55 to 70 percent. A real case with the cache has not been measured yet.

## The question

Of the last 16 orders, 8 ended in a playable case, and only one passed with its first draft. Every repair starts a new round of nod, so retries looked like the cost.

## How we measured

All of nod's AI calls pass through our own bridge. Since 28 December it notes the tokens, the cost and the time of each call, never the text ([#102](https://github.com/darth-dodo/on-the-fly/pull/102)). Together with the timeline of each case ([#101](https://github.com/darth-dodo/on-the-fly/pull/101)) this gave us 117 calls for $2.58: four orders for $1.73, three of them playable, and calls that belong to no order for the rest.

## What we found

**1. Nothing came from the cache.** The number of cached tokens was 0 in every call, and each cost matched the full price in OpenRouter's list. nod sent 9.4 million tokens to get 0.3 million back.

**2. Long calls cost five times more.** Haiku 5.5 changes its price at 100,000 tokens.

| Calls | Number | Tokens sent | Cost | Share of the cost |
|---|---|---|---|---|
| Under 100,000 tokens | 89 | 5.9 million | $0.73 | 28% |
| Over 100,000 tokens | 28 | 3.5 million | $1.85 | 72% |

**3. First drafts are nearly always unfair.** 15 of 16 had problems. The most common one, in 13 of the 16 orders: a clue that does not fit its place.

So retries do matter, but they multiply a price that was too high in the first place.

## Testing the cache

We sent the same 26,600 tokens twice, in three ways:

| Request | First call | Second call |
|---|---|---|
| As nod sends it | $0.0027 | $0.0027 |
| `cache_control` at the top level | $0.0033 | $0.0033 |
| `cache_control` on the text itself | $0.0033 | **$0.0003** |

The top level field looked simplest. In our test it paid for writing to the cache twice and never read from it. Marks on the text work.

Then the same in nod's shape, with tools and tool results: a step of 26,940 tokens fell from $0.0027 to $0.0003, and one of 108,031 tokens from $0.0540 to $0.0071. All tests together cost about 10 cents.

## What we changed

This is live since 28 December 2026 ([#138](https://github.com/darth-dodo/on-the-fly/pull/138)), and the saving on a real case is not measured yet. The bridge adds up to three marks to each Claude request: after the tools, after the instructions and after the latest text ([#134](https://github.com/darth-dodo/on-the-fly/issues/134)). nod stays as it is. If the marking fails, the call goes out unchanged.

## What we did not do

- **A better model for everything.** The same calls with Sonnet 5.6 would have cost 9.4 million x $2 + 0.3 million x $10 for each million, about **$22 instead of $2.58**, or 8 times as much. Each token sent costs 20 times more below 100,000 tokens and 4 times more above. We estimate that better first drafts would not make up for that, but we did not test it. It may still be right for a very small job, such as rewriting one clue.
- **A smaller memory for nod**, to stay under 100,000 tokens. It looked like an easy 57 percent. But nod's instructions and tools take about 50,000 tokens alone, so it would shorten its memory every few steps, pay for each summary and empty the cache. With the cache a long call costs under a cent.

## What we know, expect and do not know

**Measured**
- $2.58 for 117 calls, none of it cached, 72 percent of it above 100,000 tokens
- A cached call costs a tenth of a normal one, and about an eighth above 100,000 tokens

**Expected**
- The same 117 calls for $0.75 if 90 percent comes from the cache, and for $1.15 if it is 75 percent

**Unknown**
- How much nod changes between two calls, which decides how much is really read from the cache
- Whether 58 cents is typical: it comes from three playable cases on one morning
- Where the calls that belong to no order come from. Some were test cases. They cost $0.85. If some of them were work on these cases, 58 cents is too low

> **Result with a real case: not measured yet.** Add the cost, the cached share and the number of drafts here.

## What comes next

1. **Better first drafts:** facts on the board that clues can rest on ([#114](https://github.com/darth-dodo/on-the-fly/issues/114)).
2. **Smaller repairs:** one short call that rewrites only the broken clue, instead of a new round of nod ([#135](https://github.com/darth-dodo/on-the-fly/issues/135)).
3. **Evals:** fixed examples that show whether the solver refuses fair cases, since each mistake costs a repair ([#140](https://github.com/darth-dodo/on-the-fly/issues/140)).

## What we would do again

Measure before fixing. One day of numbers moved the work from the likely cause to the real one, and two cent-sized tests ruled out a field that would have made every call dearer.
