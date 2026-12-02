# Use Case 3: Merchant Processing

## Description

Merchant receives incoming orders, reviews order details, and manages order preparation workflow. This use case covers the merchant's perspective from order notification to marking order as ready for delivery.

## Actors

- **Primary Actor**: Merchant (restaurant owner/staff)
- **Secondary Actors**: System (order management, notification service, kitchen display)

## Preconditions

1. Merchant is authenticated and has access to merchant dashboard
2. New order has been placed by customer
3. Order is in CONFIRMED status

## Postconditions

1. Order status updated to PREPARING or READY
2. Merchant has reviewed and accepted/rejected order
3. Kitchen is notified of order details
4. Customer receives status update

## Basic Flow

1. Merchant receives new order notification
2. Merchant views order details (items, customizations, customer info)
3. Merchant accepts or rejects order
4. If accepted: Merchant starts preparation
5. Merchant updates order status to PREPARING
6. Kitchen receives order details for preparation
7. Merchant marks order as READY when complete
8. System notifies delivery dispatch system

## Alternative/Exception Flows

### Flow 1: Order Rejected

- **Step**: Merchant rejects order due to capacity or ingredient shortage
- **Resolution**: System notifies customer, refunds payment, updates order status to CANCELLED

### Flow 2: Preparation Delay

- **Step**: Merchant cannot prepare order within estimated time
- **Resolution**: Merchant updates estimated ready time, system notifies customer

### Flow 3: Partial Order Fulfillment

- **Step**: Some items unavailable during preparation
- **Resolution**: Merchant marks unavailable items, system adjusts order total and notifies customer

### Flow 4: Order Timeout

- **Step**: Merchant does not respond to order within time limit
- **Resolution**: System auto-rejects order, notifies customer, refunds payment

## Activity Diagram

![Activity Diagram](../../public/UC3%20Merchant%20Order%20Processing%20Activity.png)

## Sequence Diagram

![Sequence Diagram](../../public/UC3%20Merchant%20Order%20Processing%20Sequence.png)

## Technical Notes

- Order status transitions: CONFIRMED → PREPARING → READY
- Real-time notifications via SSE to merchant dashboard
- Kitchen display system integration for order tickets
- Merchant can set preparation time estimates
- Order rejection triggers automatic refund workflow

## Related Components

- **Backend**: `app/services/order.py`, `app/services/notifications.py`
- **Frontend**: `ui/src/features/merchant/MerchantDashboard.kt`
- **Database**: `orders`, `order_items`, `merchants`, `notifications` tables
