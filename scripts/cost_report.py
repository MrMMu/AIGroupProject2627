"""Tokens used, and an estimate of what they cost, for each conversation in the log.

Run from the top folder of the project:

    python scripts/cost_report.py                                         tokens only
    python scripts/cost_report.py --input-price 0.20 --output-price 0.80  tokens and cost
    python scripts/cost_report.py --code P03                              one participant

The two prices are for ONE MILLION tokens, in whatever currency you are charged in.
Tokens sent to the model (in) and tokens it writes (out) are priced separately.
The figures 0.20 and 0.80 above are examples to show the form of the command. They
are not any provider's price. Look up the current prices of the model you use.

What this report cannot see:
  * Only model calls made by the agent loop are in the log. A call made anywhere
    else (reading a CV into a profile, making embeddings for the knowledge base)
    is not, so the true cost is a little higher than the estimate.
  * The practice model's token counts are rough: about four characters to a token.
  * A provider may charge less for text it has seen before, or more for some
    features. The estimate is tokens multiplied by the prices you give, no more.
"""
import argparse
import math
import sys

from logfile import DB, by_conversation, read_events, table


def cost(tokens_in: int, tokens_out: int, input_price: float, output_price: float) -> float:
    """What these tokens cost, given the price of a million tokens in and a million out."""
    return tokens_in / 1_000_000 * input_price + tokens_out / 1_000_000 * output_price


def conversations(events: list) -> list:
    """One dictionary for each conversation that called the model at least once:
    session_id, participant_code, messages, model_calls, tokens_in, tokens_out,
    largest_call (the most tokens sent in a single call) and models (the names
    recorded with the calls, if your log records them)."""
    rows = []
    for session_id, group in by_conversation(events).items():
        calls = [event["details"] for event in group if event["type"] == "model_call"]
        if not calls:
            continue
        sent = [int(call.get("prompt_tokens") or 0) for call in calls]
        rows.append(
            {
                "session_id": session_id,
                "participant_code": group[0]["participant_code"],
                "messages": sum(1 for event in group if event["type"] == "user_message"),
                "model_calls": len(calls),
                "tokens_in": sum(sent),
                "tokens_out": sum(int(call.get("completion_tokens") or 0) for call in calls),
                "largest_call": max(sent),
                "models": sorted({str(call["model"]) for call in calls if call.get("model")}),
            }
        )
    return rows


def is_practice(row: dict) -> bool:
    """True if the log says every call in this conversation went to the practice model."""
    return bool(row["models"]) and all(name.startswith("practice model") for name in row["models"])


def report(rows: list, input_price: float | None = None, output_price: float | None = None) -> str:
    """The report as text. Without prices it shows tokens only."""
    if not rows:
        return "No model calls are in the log yet. Use the agent first, then run this again."
    priced = input_price is not None and output_price is not None
    headings = ["Conversation", "Code", "Messages", "Model calls", "Tokens in", "Tokens out", "Largest call"]
    lines, total = [], 0.0
    for row in rows:
        line = [
            row["session_id"][:8],
            row["participant_code"] or "(none)",
            row["messages"],
            row["model_calls"],
            row["tokens_in"],
            row["tokens_out"],
            row["largest_call"],
        ]
        if priced:
            # The practice model is free, whatever the prices are.
            price = 0.0 if is_practice(row) else cost(row["tokens_in"], row["tokens_out"], input_price, output_price)
            total += price
            line.append(f"{price:.4f}")
        lines.append(line)
    paid = [row for row in rows if not is_practice(row)]
    unnamed = [row for row in rows if not row["models"]]
    out = [table(headings + (["Estimated cost"] if priced else []), lines), ""]

    tokens_in = sum(row["tokens_in"] for row in rows)
    tokens_out = sum(row["tokens_out"] for row in rows)
    out.append(
        f"Total: {len(rows):,} conversations, {sum(row['model_calls'] for row in rows):,} model calls, "
        f"{tokens_in:,} tokens in, {tokens_out:,} tokens out."
    )
    if priced:
        # The average is over the conversations that cost something to run. Counting the
        # free ones would make a real conversation look cheaper than it is.
        average = f", {total / len(paid):.4f} for an average conversation" if paid else ""
        out.append(
            f"Estimated cost: {total:.4f} in all{average}, "
            f"at {input_price:g} for a million tokens in and {output_price:g} for a million out (your figures)."
        )
        if len(paid) < len(rows):
            out.append(
                "Conversations answered by the practice model are counted as costing nothing, and are left out of the average"
                + (f": it is over {len(paid):,} of the {len(rows):,}." if paid else ". No other conversation is here, so no average is given.")
            )
    else:
        out.append(
            "No prices were given, so no cost is shown. Add --input-price and --output-price "
            "(for a million tokens each) with your provider's current prices."
        )
    if unnamed:
        which = "" if len(unnamed) == len(rows) else f" for {len(unnamed):,} of these conversations"
        priced_as = ("It is" if len(unnamed) == 1 else "They are") + " priced as if a real model answered. "
        out.append(
            f"The log does not say which model answered{which}. "
            + (priced_as if priced else "")
            + "Where the practice model answered, the token counts are rough and the true cost is nothing."
        )
    out.append(
        "Not counted: model calls made outside the agent loop, such as reading a CV into a "
        "profile or making embeddings. The log does not record them."
    )
    return "\n".join(out)


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="Tokens and estimated cost for each conversation in the log.")
    parser.add_argument("--input-price", type=float, help="price of one million tokens sent to the model")
    parser.add_argument("--output-price", type=float, help="price of one million tokens written by the model")
    parser.add_argument("--code", default="", help="only this participant code, for example P03")
    parser.add_argument("--db", default=str(DB), help="the log file to read (default: the one the back end writes)")
    options = parser.parse_args(arguments)
    if (options.input_price is None) != (options.output_price is None):
        parser.error("give both --input-price and --output-price, or neither")
    if any(price is not None and not (math.isfinite(price) and price >= 0) for price in (options.input_price, options.output_price)):
        parser.error("a price must be a number, and cannot be less than nothing")
    print(report(conversations(read_events(options.db, options.code)), options.input_price, options.output_price))
    return 0


if __name__ == "__main__":
    sys.exit(main())
