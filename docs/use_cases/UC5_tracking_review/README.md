# Use Case 5: Tracking & Reorder

## Description

Customer tracks the real-time status of an active order and can quickly reorder items from a previous order. This use case combines live order tracking with a convenience feature for repeat purchases.

## Actors

- **Primary Actor**: Customer (end-user)
- **Secondary Actors**: System (SSE notification stream), Delivery Partner (location updates)

## Preconditions

1. Customer is authenticated
2. Customer has at least one existing order (for tracking) or past order history (for reorder)

## Postconditions

1. Customer sees the current order status and ETA
2. Customer can review the full order timeline
3. Customer can create a new order from a previous order with one action

## Basic Flow

### Order Tracking

1. Customer opens the order tracking screen
2. System fetches the current order status
3. System subscribes to an SSE stream for live updates
4. System displays order status timeline (Pending, Confirmed, Preparing,
   Ready for pickup, Dispatched, Delivering, Delivered)
5. Delivery partner details (driver name, phone, vehicle, tracking URL) are
   shown from the `deliveries` record
6. System shows the estimated delivery time
7. On completion, system closes the SSE stream and shows the final status

### Reorder

1. Customer opens the order history
2. Customer selects a previous order
3. Customer taps the "Reorder" action
4. System copies all order items and modifiers into the cart
5. System re-validates menu availability and current prices
6. Customer is redirected to the cart to confirm checkout

## Alternative/Exception Flows

### Flow 1: Menu Item No Longer Available

- **Step**: A reordered item has been removed or is unavailable
- **Resolution**: System flags the item, removes it from the cart, and informs the customer

### Flow 2: Price Changed Since Last Order

- **Step**: Prices have changed since the original order
- **Resolution**: System shows the new prices and requires explicit confirmation before checkout

### Flow 3: SSE Connection Lost

- **Step**: Network interruption breaks the live stream
- **Resolution**: System automatically reconnects with backoff and falls back to polling

### Flow 4: Order Not Found

- **Step**: Order ID is invalid or belongs to another customer
- **Resolution**: System returns a not-found error and redirects to the order history

## Activity Diagram

![Activity Diagram](../../public/UC5%20Tracking%20%26%20Post-purchase%20Activity.png)

## Sequence Diagram

![Sequence Diagram](../../public/UC5%20Tracking%20%26%20Post-purchase%20Sequence.png)

## Technical Notes

- Live updates use Server-Sent Events (`GET /v1/notifications/stream`)
- Order status enum: `PENDING`, `CONFIRMED`, `PREPARING`, `READY_FOR_PICKUP`,
  `DISPATCHED`, `DELIVERING`, `DELIVERED`, `CANCELLED`, `REFUNDED`
- Delivery status enum: `PENDING_DISPATCH`, `DRIVER_ASSIGNED`,
  `DRIVER_EN_ROUTE_TO_PICKUP`, `PICKED_UP`, `IN_TRANSIT`, `DELIVERED`,
  `FAILED`, `CANCELLED`
- Reorder validates modifiers against the current `modifiers` table
- Cached order history is stored locally on the device for offline viewing
- Review submission after completion is handled by the reviews service

## Related Components

- **Backend**: `app/services/order.py`, `app/services/notifications.py`,
  `app/services/review.py`
- **Frontend**: `ui/app/src/main/java/.../features/orders/`
- **Database**: `orders`, `order_items`, `deliveries`, `reviews` tables
