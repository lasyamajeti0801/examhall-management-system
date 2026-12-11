import json
from channels.generic.websocket import AsyncWebsocketConsumer


class ExamEventsConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        self.groups_joined = [f"user_{user.id}"]
        if user.institution_id:
            self.groups_joined.append(f"inst_{user.institution_id}")

        for g in self.groups_joined:
            await self.channel_layer.group_add(g, self.channel_name)

        await self.accept()
        await self.send(text_data=json.dumps({"event": "connected", "user_id": str(user.id)}))

    async def disconnect(self, close_code):
        for g in getattr(self, "groups_joined", []):
            await self.channel_layer.group_discard(g, self.channel_name)

    async def exam_event(self, event):
        await self.send(text_data=json.dumps({"event": event["event"], "payload": event["payload"]}))
