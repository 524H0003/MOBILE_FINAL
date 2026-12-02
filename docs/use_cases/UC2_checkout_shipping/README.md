# Use Case 2: Checkout & Shipping

## Description

Customer completes the ordering process by reviewing cart contents, providing shipping information, and confirming the order. This use case finalizes the transaction and prepares the order for merchant processing.

## Actors

- **Primary Actor**: Customer (end-user)
- **Secondary Actors**: System (payment validation, order creation, notification service)

## Preconditions

1. Customer has items in the cart
2. Customer is authenticated
3. Shipping address is available in customer profile

## Postconditions

1. Order is created in the system
2. Payment is processed (if applicable)
3. Customer receives order confirmation
4. Merchant is notified of new order

## Basic Flow

1. Customer views cart contents
2. Customer reviews order summary
3. Customer enters or confirms shipping address
4. Customer selects delivery time slot
5. Customer reviews order total
6. Customer confirms order
7. System validates payment (if required)
8. System creates order record
9. System sends confirmation notification
10. Customer receives order confirmation

## Alternative/Exception Flows

### Flow 1: Invalid Shipping Address

- **Step**: Customer enters invalid shipping address
- **Resolution**: System validates address format and rejects invalid entries

### Flow 2: Payment Failed

- **Step**: Payment processing fails
- **Resolution**: System displays error and allows customer to retry or choose alternative payment

### Flow 3: Out of Stock Items

- **Step**: Some items in cart are out of stock
- **Resolution**: System removes out-of-stock items and updates total

### Flow 4: Delivery Time Unavailable

- **Step**: Selected delivery time slot is fully booked
- **Resolution**: System suggests alternative time slots

## Activity Diagram

![Activity Diagram](../../public/UC2%20Checkout%20%26%20Real-time%20Shipping%20Activity.png)

## Sequence Diagram

![Sequence Diagram](../../public/UC2%20Checkout%20%26%20Real-time%20Shipping%20Sequence.png)

## Technical Notes

- Order creation involves transaction management for data consistency
- Payment is provider-abstracted: `MockPaymentAdapter` by default, or the
  MoMo / VNPay HTTP adapter when `payment_provider=LIVE`
- Order status transitions: `PENDING` → `CONFIRMED` → `PREPARING` →
  `READY_FOR_PICKUP` → `DISPATCHED` → `DELIVERING` → `DELIVERED`
  (plus `CANCELLED` / `REFUNDED`)
- The shipping address is stored as an `Address` value object (JSONB) carrying
  `address`, `latitude`, and `longitude`
- Notification system uses Server-Sent Events (SSE) for order updates

## Related Components

- **Backend**: `app/services/order.py`, `app/services/payment.py`,
  `app/services/delivery.py`, `app/services/notifications.py`
- **Frontend**: `ui/app/src/main/java/.../features/checkout/`
- **Database**: `orders`, `order_items`, `users`, `payments` tables
