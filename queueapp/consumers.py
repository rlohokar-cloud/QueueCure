import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .models import Patient, ClinicSettings


def get_queue_status_data():
    current_serving = Patient.objects.filter(status='serving').first()
    waiting_patients = Patient.objects.filter(status='waiting').order_by('token_number')
    waiting_count = waiting_patients.count()

    settings = ClinicSettings.objects.first()
    avg_time = settings.average_consultation_time if settings else 10

    patients_ahead = waiting_count

    estimated_wait_time = patients_ahead * avg_time

    data = {
        'current_serving': {
            'id': current_serving.id,
            'name': current_serving.name,
            'token_number': current_serving.token_number,
            'status': current_serving.status,
        } if current_serving else None,
        'waiting_count': waiting_count,
        'patients_ahead': patients_ahead,
        'estimated_wait_time': estimated_wait_time,
        'average_consultation_time': avg_time,
        'patients': list(Patient.objects.all().order_by('-created_at').values(
            'id', 'name', 'token_number', 'status', 'created_at'
        )),
    }
    return data


def broadcast_queue_update():
    channel_layer = get_channel_layer()
    data = get_queue_status_data()
    async_to_sync(channel_layer.group_send)(
        'queue_updates',
        {
            'type': 'queue_update',
            'data': data,
        }
    )


class QueueConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add('queue_updates', self.channel_name)
        await self.accept()
        # Send current queue state on connection
        data = get_queue_status_data()
        await self.send(text_data=json.dumps(data))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard('queue_updates', self.channel_name)

    async def queue_update(self, event):
        await self.send(text_data=json.dumps(event['data']))
