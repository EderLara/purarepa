"""Serializers for the orders app."""
# pylint: disable=no-member

from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from products.models import Product

from .models import Order, OrderItem, PaymentProof


class OrderCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating an order with its items."""

    items = serializers.ListField(child=serializers.DictField())

    class Meta:
        """Meta options for OrderCreateSerializer."""

        model = Order
        fields = ('payment_method', 'items')

    @transaction.atomic
    def create(self, validated_data):
        """Create an order, update stock, and calculate total."""
        items = validated_data.pop('items')
        order = Order.objects.create(
            user=self.context['request'].user,
            total=Decimal('0.00'),
            **validated_data,
        )
        total = Decimal('0.00')
        for item in items:
            prod = Product.objects.select_for_update().get(id=item['product_id'])
            if prod.stock < item['quantity']:
                raise serializers.ValidationError(
                    f"Stock insuficiente: {prod.name}"
                )
            prod.stock -= item['quantity']
            prod.save()
            OrderItem.objects.create(
                order=order,
                product=prod,
                quantity=item['quantity'],
                unit_price=prod.price,
            )
            total += prod.price * item['quantity']
        order.total = total
        order.save()
        return order


class PaymentProofSerializer(serializers.ModelSerializer):
    """Serializer for uploading a payment proof file."""

    class Meta:
        """Meta options for PaymentProofSerializer."""

        model = PaymentProof
        fields = ('file',)
