# Good Daze — Store Owner Guide (1 page)

Admin address: **your-site-address/admin/**. Always click **Log out** (top right in admin) or **Sign Out**
(site menu) when you're done, especially on a shared device. Your admin login also ends when you close the browser.

## Your daily routine
1. **Admin → Orders.** New orders show *Pending*. Use the filters on the right (status, payment, fulfillment).
2. **Check the payment yourself.**
   - **GCash / bank transfer:** open your real GCash/bank transaction history and find the amount and the customer's
     reference number. **Never mark an order paid from a screenshot alone.**
   - **COD:** leave as *Unpaid* until the cash is collected.
3. Open the order. Click **Mark as Paid** (only after step 2) and/or **Mark as Shipped**. Then fill in the
   **Courier** and **Tracking number** (or the **Meetup details**) and press **Save**. Customers see these on *Track Order*.
4. To cancel an order, set its **Order status** to *Cancelled* and Save (or use *Actions → Cancel selected orders*).
   Stock is returned automatically, once.

## Products and stock
- **Admin → Products → Add product.** Fill in name, category, price, **Material** and **Fit notes**, then add one
  **variant** row per size/color (each with its own SKU and stock) and upload photos below. Tick **Is published** to show it.
- Quick stock changes: **Admin → Product variants** — edit the *Stock quantity* column and Save.
  Filter **Stock Level → Low Stock** to see what needs restocking.
- A product with *Is published* unticked is hidden from the shop (use it for upcoming drops).

## What the customer gets
Order reference (e.g. `GD-A3F2B91C`) on screen, plus an email if they entered one. They track the order with
reference + phone number.

## Adding a helper (not a full admin)
Admin → Users → Add user → tick **Staff status** → under *Groups* pick **Store Staff** → Save. Do **not** tick
*Superuser*. Store Staff can manage products and update orders, but cannot delete orders or manage users.

## If something looks wrong
Don't edit totals or delete orders. Note the order reference and contact your developer.
