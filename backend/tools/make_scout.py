"""Creates or updates the agent that watches official scam warnings, deploys it, runs it once and saves the list.

python backend/tools/make_scout.py            update the agent in config.py, or create one if there is none
python backend/tools/make_scout.py --run      only run it
"""
import asyncio
import json
import sys
import time

from _env import client as _checks_the_key

import config
import scout


async def main():
    _checks_the_key()
    agent = config.scout_agent()
    if "--run" not in sys.argv:
        async with scout.client() as http:
            if agent:
                await scout.call(http, "PUT", f"/v1/agents/{agent}/instructions", {"data": scout.INSTRUCTIONS})
                await scout.call(http, "PATCH", f"/v1/agents/{agent}/settings", {k: v for k, v in scout.SETTINGS.items() if k != "version"})
            else:
                agent = (await scout.call(http, "POST", "/v2/agents", {"name": "teeka-scam-watch", "instructions": scout.INSTRUCTIONS, "settings": scout.SETTINGS}))["id"]
                print("created. Put this in config.py as SCOUT_AGENT:", agent)
            await scout.call(http, "POST", f"/v2/agents/{agent}/versions", {"note": "from make_scout.py"})
            await scout.call(http, "POST", f"/v2/agents/{agent}/deploy", {})
    began = time.time()
    found = await scout.search(agent)
    print(f"{len(found)} usable warnings in {time.time() - began:.0f}s")
    print(json.dumps(found, ensure_ascii=False, indent=1))
    if len(found) >= 2:
        scout.SAVED.write_text(json.dumps({"checked": time.time(), "scams": found}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print("saved")


asyncio.run(main())
