from abc import ABC, abstractmethod
import logging
from typing import Dict, Any, List
from app.core.sockets import sio

logger = logging.getLogger("notifications")

class NotificationProvider(ABC):
    @abstractmethod
    async def send_broadcast_alert(self, donor_user_ids: List[str], payload: Dict[str, Any]):
        pass

    @abstractmethod
    async def send_donor_update(self, requestor_user_id: str, payload: Dict[str, Any]):
        pass

    @abstractmethod
    async def send_fulfillment_update(self, payload: Dict[str, Any]):
        pass

    @abstractmethod
    async def send_escalation_alert(self, payload: Dict[str, Any]):
        pass

class SocketNotificationProvider(NotificationProvider):
    async def send_broadcast_alert(self, donor_user_ids: List[str], payload: Dict[str, Any]):
        # Broadcast to specific donor user rooms and role_DONOR
        for user_id in donor_user_ids:
            await sio.emit("new_emergency_broadcast", payload, room=f"user_{user_id}")
        await sio.emit("new_emergency_broadcast", payload, room="role_DONOR")
        logger.info(f"Broadcast alert sent to {len(donor_user_ids)} donors: {payload}")

    async def send_donor_update(self, requestor_user_id: str, payload: Dict[str, Any]):
        await sio.emit("donor_response_updated", payload, room=f"user_{requestor_user_id}")
        await sio.emit("donor_response_updated", payload, room="role_ADMIN")
        logger.info(f"Donor update sent to user_{requestor_user_id}: {payload}")

    async def send_fulfillment_update(self, payload: Dict[str, Any]):
        await sio.emit("unit_fulfillment_progress", payload)
        logger.info(f"Fulfillment update emitted globally: {payload}")

    async def send_escalation_alert(self, payload: Dict[str, Any]):
        await sio.emit("emergency_escalation_alert", payload, room="role_ADMIN")
        await sio.emit("emergency_escalation_alert", payload, room="role_DONOR")
        logger.info(f"Escalation alert emitted: {payload}")

notification_provider = SocketNotificationProvider()
