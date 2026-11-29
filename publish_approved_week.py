"""Publish the owner-approved November 30 to December 6, 2026 batch once."""
from datetime import date, datetime, timedelta, timezone
import argparse
import os
from zoneinfo import ZoneInfo

import publisher

FIRST = date(2026, 11, 30)
LAST = FIRST + timedelta(days=6)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    base = publisher.ROOT
    config = publisher.load(base / "config.json")
    local_day = now.astimezone(ZoneInfo(config["target_timezone"])).date()
    if local_day > LAST:
        print("The approved seven-day campaign has ended.")
        return

    week = base / "approved-week"
    config.update(enabled=True, first_day=FIRST.isoformat(), queue_limit_per_channel=10,
                  asset_base_url="https://raw.githubusercontent.com/Acryxis/solacen-organic/main/approved-week/assets",
                  evergreen_rotation=False, maximum_cycle=1, campaign="solacen_7day_2026")
    posts = publisher.load(week / "posts.json")
    expected_slots = config["slot_order"]
    if len(posts) != 28 or any(p["day"] != i // 4 + 1 or p["slot"].lower() != expected_slots[i % 4]
                               for i, p in enumerate(posts)):
        raise ValueError("Expected exactly four approved slots for each of seven days.")
    queue = []
    for post in posts:
        caption = f"{post['hook']}\n\n{post['caption']}"
        queue.append(dict(id=f"week20261130_{post['id']}", family=post["product"],
                          time_slot=post["slot"].lower(), hook=post["hook"], review_state="ready",
                          format="post", assets=[post["file"].split("/")[-1]], alt=post["hook"],
                          instagram_caption=caption, facebook_caption=caption))

    key = os.environ.get("BUFFER_API_KEY", "").strip()
    if args.write and not key:
        raise ValueError("Buffer key missing.")
    publisher.ROOT = week
    result = publisher.run(config, queue, publisher.Buffer(key), now, write=args.write)
    if args.write and result["alerts"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
