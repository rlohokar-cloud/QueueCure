from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view
from django.db.models import Max
from .models import Patient, ClinicSettings
from .serializers import PatientSerializer, ClinicSettingsSerializer
from .consumers import broadcast_queue_update


@api_view(['GET'])
def api_root(request):
    return Response({
        'message': 'Queue Cure API is running',
        'frontend': 'Run `cd frontend && npm start` and open http://localhost:3000',
        'endpoints': {
            'admin': '/admin/',
            'patients': '/api/patients/',
            'add_patient': '/api/patients/add/',
            'queue_status': '/api/queue/status/',
            'call_next': '/api/queue/call-next/',
            'update_settings': '/api/settings/update/',
        }
    })


class AddPatientView(APIView):
    def post(self, request):
        name = request.data.get('name', '').strip()
        if not name:
            return Response(
                {'error': 'Patient name is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        max_token = Patient.objects.aggregate(Max('token_number'))
        next_token = (max_token['token_number__max'] or 0) + 1

        patient = Patient.objects.create(
            name=name,
            token_number=next_token,
            status='waiting'
        )

        broadcast_queue_update()

        serializer = PatientSerializer(patient)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CallNextView(APIView):
    def post(self, request):
        current_serving = Patient.objects.filter(status='serving').first()
        if current_serving:
            current_serving.status = 'completed'
            current_serving.save()

        next_patient = Patient.objects.filter(
            status='waiting'
        ).order_by('token_number').first()

        if next_patient:
            next_patient.status = 'serving'
            next_patient.save()
            broadcast_queue_update()
            serializer = PatientSerializer(next_patient)
            return Response({
                'message': f'Now serving Token {next_patient.token_number}',
                'patient': serializer.data
            })
        else:
            broadcast_queue_update()
            return Response({
                'message': 'No patients in queue',
                'patient': None
            })


class QueueStatusView(APIView):
    def get(self, request):
        current_serving = Patient.objects.filter(status='serving').first()
        waiting_patients = Patient.objects.filter(
            status='waiting'
        ).order_by('token_number')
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
        }
        return Response(data)


class UpdateSettingsView(APIView):
    def post(self, request):
        avg_time = request.data.get('average_consultation_time')
        if avg_time is None:
            return Response(
                {'error': 'average_consultation_time is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            avg_time = int(avg_time)
            if avg_time < 1:
                raise ValueError
        except (ValueError, TypeError):
            return Response(
                {'error': 'average_consultation_time must be a positive integer'},
                status=status.HTTP_400_BAD_REQUEST
            )

        settings = ClinicSettings.objects.first()
        if not settings:
            settings = ClinicSettings.objects.create(
                average_consultation_time=avg_time
            )
        else:
            settings.average_consultation_time = avg_time
            settings.save()

        broadcast_queue_update()

        serializer = ClinicSettingsSerializer(settings)
        return Response(serializer.data)


class PatientListView(APIView):
    def get(self, request):
        patients = Patient.objects.all().order_by('-created_at')
        serializer = PatientSerializer(patients, many=True)
        return Response(serializer.data)
