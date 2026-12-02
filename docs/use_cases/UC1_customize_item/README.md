# Use Case 1: Customize Item

## Description

Customer customizes menu items by adding or removing modifiers (such as extra toppings, sauces, or dietary preferences) before adding them to the cart. This use case enables personalized orders while maintaining menu consistency.

## Actors

- **Primary Actor**: Customer (end-user)
- **Secondary Actors**: System (menu validation, inventory check)

## Preconditions

1. Customer is authenticated and has access to the menu
2. Menu items are available for customization
3. Customer has selected at least one menu item to order

## Postconditions

1. Menu item is customized with selected modifiers
2. Customized item is added to the cart with correct pricing
3. Customer can proceed to checkout or continue browsing

## Basic Flow

1. Customer views menu item details
2. Customer selects modifiers from available options
3. System validates modifier availability and pricing
4. Customer confirms customization
5. System updates item price based on modifiers
6. Customized item is added to cart
7. Customer receives confirmation

## Alternative/Exception Flows

### Flow 1: Modifier Unavailable

- **Step**: Customer selects a modifier that is out of stock
- **Resolution**: System displays error message and removes unavailable modifier from selection

### Flow 2: Invalid Customization

- **Step**: Customer attempts to add invalid modifier combination
- **Resolution**: System validates constraints and rejects invalid combinations

### Flow 3: Price Calculation Error

- **Step**: System fails to calculate total price
- **Resolution**: System displays error and allows customer to retry

## Activity Diagram

![Activity Diagram](../../public/UC1%20Browse%20%26%20Customize%20Item%20Activity.png)

## Sequence Diagram

![Sequence Diagram](../../public/UC1%20Browse%20%26%20Customize%20Item%20Sequence.png)

## Technical Notes

- Modifiers are stored in the `modifiers` table with `menu_item_id` foreign key
- Modifier relationships are many-to-many via `modifier_items` junction table
- Price calculation considers base price + modifier prices
- Customization state is tracked in the order items
- Real-time inventory validation prevents overselling

## Related Components

- **Backend**: `app/services/menu.py`, `app/services/order.py`
- **Frontend**: `ui/src/features/menu/CustomizeItemScreen.kt`
- **Database**: `modifiers`, `modifier_items`, `menu_items` tables
