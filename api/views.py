from django.db.models import Q
from rest_framework import viewsets, status, views
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from .models import Trip, Participant, Expense
from .serializers import TripSerializer, ParticipantSerializer, ExpenseSerializer, UserSerializer

class AuthView(views.APIView):
    permission_classes = []
    
    def post(self, request, *args, **kwargs):
        action = request.data.get('action')
        username = request.data.get('username')
        password = request.data.get('password')

        if action == 'register':
            serializer = UserSerializer(data=request.data)
            if serializer.is_valid():
                user = serializer.save()
                token, _ = Token.objects.get_or_create(user=user)
                return Response({'token': token.key})
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
        elif action == 'login':
            user = authenticate(username=username, password=password)
            if user:
                token, _ = Token.objects.get_or_create(user=user)
                return Response({'token': token.key})
            return Response({'error': 'Invalid Credentials'}, status=status.HTTP_400_BAD_REQUEST)

class TripViewSet(viewsets.ModelViewSet):
    serializer_class = TripSerializer

    def get_queryset(self):
        return Trip.objects.filter(
            Q(owner=self.request.user) | Q(collaborators=self.request.user)
        ).distinct().order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=['post'], url_path='join/(?P<join_code>\w+)')
    def join(self, request, join_code=None):
        try:
            trip = Trip.objects.get(join_code=join_code.upper())
            if request.user != trip.owner:
                trip.collaborators.add(request.user)
            return Response({'status': 'joined', 'id': trip.id})
        except Trip.DoesNotExist:
            return Response({'error': 'Invalid Join Code'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['get'])
    def settle(self, request, pk=None):
        trip = self.get_object()
        expenses = trip.expenses.all()
        participants = trip.participants.all()
        
        if not participants:
            return Response([])

        balances = {p.id: {"name": p.name, "upi_id": p.upi_id, "balance": 0.0} for p in participants}

        for exp in expenses:
            amount = float(exp.amount)
            split_among = exp.split_among.all()
            
            if not split_among.exists():
                split_among = participants
                
            if len(split_among) > 0:
                per_person = amount / len(split_among)
                balances[exp.paid_by.id]["balance"] += amount
                
                for p in split_among:
                    balances[p.id]["balance"] -= per_person

        debtors, creditors = [], []
        for p_id, data in balances.items():
            if data["balance"] < -0.01:
                debtors.append({"id": p_id, "name": data["name"], "amount": abs(data["balance"])})
            elif data["balance"] > 0.01:
                creditors.append({"id": p_id, "name": data["name"], "upi_id": data["upi_id"], "amount": data["balance"]})

        transactions = []
        i, j = 0, 0
        while i < len(debtors) and j < len(creditors):
            debtor = debtors[i]
            creditor = creditors[j]
            amount = min(debtor["amount"], creditor["amount"])

            transactions.append({
                "from": debtor["name"],
                "from_id": debtor["id"],
                "to": creditor["name"],
                "to_id": creditor["id"],
                "upi_id": creditor["upi_id"],
                "amount": round(amount, 2)
            })

            debtor["amount"] -= amount
            creditor["amount"] -= amount

            if debtor["amount"] < 0.01: i += 1
            if creditor["amount"] < 0.01: j += 1

        return Response(transactions)

class ParticipantViewSet(viewsets.ModelViewSet):
    queryset = Participant.objects.all()
    serializer_class = ParticipantSerializer

class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer