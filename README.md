# BYTE & BILL – Canteen Ordering and Billing System

## Requirements
- Python 3.8+
- No external libraries required.

## Run
1. Extract the ZIP folder.
2. Keep `byte_and_bill.py` and the CSV files together.
3. Open Command Prompt / Terminal in this folder.
4. Run: `python byte_and_bill.py`

## Customer menu
1. View food menu
2. Place new order
3. Track my order (Order ID + mobile number)
4. Admin login
5. Exit

## Admin panel (password protected)
Default password: `admin123` (the password is visible while typing)  (change `ADMIN_PASSWORD` at the top of `byte_and_bill.py`)

Manage menu / stock, update order status, order history, sales report,
best-selling items, customer feedback, customers & loyalty points.

## Features
- Plain black & white screens with a bold BYTE & BILL welcome banner
- Mobile number is compulsory (10 digits); no date-of-birth / birthday offer
- Order type: type `1` / `2`, or `D` / `T`, or `Dine in` / `Takeaway` (not case sensitive)
- 10% discount on every order ABOVE Rs. 500 (live "add more to unlock" hint in the cart)
- Cart view: add more, remove item, cancel, proceed to billing
- Boxed receipt with short Order ID (e.g. `BB20261130-001`)
- Stock validation, low-stock warning, automatic stock reduction
- Loyalty points: 5 points on every Rs. 100 spent
- Order tracking with progress bar (Placed > Preparing > Ready > Completed)
- Sales report (gross, discount, net, average), best-sellers bar chart
- Feedback and ratings

## CSV files
- `menu.csv`: items, prices, stock
- `orders.csv`: orders and billing records
- `customers.csv`: phone, name, loyalty points
- `feedback.csv`: ratings and feedback

## Important
Old CSV files are upgraded automatically (the old `dob` column is removed, order records are kept).
Use test data during demonstration.
