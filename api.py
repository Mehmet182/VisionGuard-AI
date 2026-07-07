import asyncio
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
import uvicorn
import os

from connection.connection_redis import get_redis_client

app = FastAPI()
redis_client = get_redis_client()


@app.get("/")
async def ana_sayfa():
    # Sayfaya girildiğinde harici index.html dosyasını okuyup kullanıcıya sunuyoruz
    dosya_yolu = os.path.join(os.path.dirname(__file__), "index.html")
    with open(dosya_yolu, "r", encoding="utf-8") as f:
        html_icerik = f.read()
    return HTMLResponse(content=html_icerik)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            # Redis'teki en güncel durumları paketle
            data = {
                "vip": redis_client.get("agent_status_vip") if redis_client else None,
                "db": redis_client.get("agent_status_db") if redis_client else None,
                "night": redis_client.get("agent_status_night") if redis_client else None,
                "counter": redis_client.get("agent_status_counter") if redis_client else None
            }
            # JSON olarak sayfaya fırlat
            await websocket.send_json(data)

            # Saniyede 2 kere yenile
            await asyncio.sleep(0.5)
    except Exception as e:
        print("Bir istemci ayrıldı.")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)