# Use Case 4: Automated Dispatch

## Description

System automatically assigns available delivery partners to orders that are ready for pickup. This use case covers the dispatch logic, partner assignment, and delivery workflow management.

## Actors

- **Primary Actor**: System (automated dispatch engine)
- **Secondary Actors**: Delivery Partner (driver), Merchant (pickup point), Customer (recipient)

## Preconditions

1. Order status is READY_FOR_PICKUP
2. Delivery partners are available in the area
3. Delivery partner is online and accepting orders

## Postconditions

1. Delivery partner is assigned to order
2. Partner receives pickup and delivery instructions
3. Order status updated to DELIVERING
4. Customer and merchant notified of dispatch

## Basic Flow

1. System detects order status changed to READY_FOR_PICKUP
2. System identifies available delivery partners in proximity
3. System selects optimal partner based on distance, rating, and workload
4. System sends dispatch notification to selected partner
5. Partner accepts or rejects dispatch
6. If accepted: System assigns partner to order
7. Partner navigates to merchant for pickup
8. Partner picks up order and confirms pickup
9. Partner delivers to customer
10. Partner confirms delivery completion
11. System updates order status to DELIVERED

## Alternative/Exception Flows

### Flow 1: No Available Partners

- **Step**: No delivery partners available in area
- **Resolution**: System queues order, retries assignment periodically, notifies operations team

### Flow 2: Partner Rejects Dispatch

- **Step**: Selected partner rejects the dispatch
- **Resolution**: System selects next best partner and retries

### Flow 3: Partner Unavailable After Acceptance

- **Step**: Partner goes offline after accepting but before pickup
- **Resolution**: System reassigns order to another partner, notifies merchant

### Flow 4: Delivery Failure

- **Step**: Partner cannot complete delivery (customer unavailable, address issue)
- **Resolution**: Partner reports issue, system initiates return to merchant or reschedule

## Activity Diagram

![Activity Diagram](../../public/UC4%20Automated%20Delivery%20Dispatch%20Activity.png)

## Sequence Diagram

![Sequence Diagram](../../public/UC4%20Automated%20Delivery%20Dispatch%20Sequence.png)

## Technical Notes

- Dispatch is provider-driven: `DeliveryService.auto_dispatch()` calls the
  configured delivery adapter (`MockDeliveryAdapter` by default, or the
  AhaMove / Lalamove HTTP adapter when `delivery_provider_mode=LIVE`).
- The adapter returns the driver assignment (name, phone, vehicle, license
  plate, tracking URL) — the platform does not run its own partner-matching
  algorithm or GPS tracking.
- Distance and ETA come from the provider quote, computed from the
  `Address.latitude` / `Address.longitude` of the pickup and dropoff points
  (Haversine fallback of 3 km when coordinates are absent).
- Real-time updates are pushed to the customer over SSE
  (`GET /v1/notifications/stream`).
- Delivery status: `PENDING → ASSIGNED → PICKED_UP → DELIVERING → DELIVERED`
  (plus `FAILED` / `CANCELLED`), enforced by `Delivery.can_transition_to()`.
- Order status: `READY_FOR_PICKUP → DISPATCHED → DELIVERED`.

## Related Components

- **Backend**: `app/services/delivery.py`, `app/services/notifications.py`,
  `app/adapters/delivery.py`
- **Frontend**: `ui/app/src/main/java/.../features/delivery/`
- **Database**: `deliveries`, `orders`, `restaurants` tables
