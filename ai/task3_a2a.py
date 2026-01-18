import os
import requests
from uagents import Agent, Context, Model
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "http://localhost:8080/api/ride"

class RideMsg(Model):
    ride_id: str
    user_id: int
    km: float
    simulate_error: bool = False

producer = Agent(name="producer_agent", seed="producer_seed")

@producer.on_message(model=RideMsg)
async def handle(ctx: Context, sender: str, msg: RideMsg):
    token = os.environ.get("TOKEN", "")
    if not token:
        await ctx.send(sender, RideMsg(ride_id="ERR", user_id=0, km=0))
        return

    ctx.logger.info(f"Got task: {dict(msg)}")
    r = requests.post(
        f"{BASE_URL}/finish_ride",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "ride_id": msg.ride_id,
            "user_id": msg.user_id,
            "distance_km": msg.km,
            "simulate_error": msg.simulate_error
        },
        timeout=10,
    )
    ctx.logger.info(f"API called successfully. API result: {r.text}")
    await ctx.send(sender, RideMsg(ride_id=msg.ride_id, user_id=msg.user_id, km=msg.km))

consumer = Agent(name="consumer_agent", seed="consumer_seed")

@consumer.on_interval(period=10.0)
async def send_msg(ctx: Context):
    ctx.logger.info("Asking producer to do work...")
    await ctx.send(producer.address, RideMsg(ride_id="a2a_real_1", user_id=222, km=12.3, simulate_error=False))

@consumer.on_message(model=RideMsg)
async def handle_reply(ctx: Context, sender: str, msg: RideMsg):
    ctx.logger.info(f"Done by Producer! Response: {dict(msg)}")

if __name__ == "__main__":
    from uagents import Bureau
    b = Bureau()
    b.add(producer)
    b.add(consumer)
    b.run()
