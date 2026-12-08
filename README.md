# Smart Tourism Mangaluru

Frontend: HTML, CSS, JavaScript. Backend: Python Flask. Database: MySQL.

## Setup
1. Install Python 3.9+ and MySQL.
2. Install packages: `pip install -r requirements.txt`
3. Create the database and sample data: `mysql -u root -p < schema.sql`
4. Set your MySQL login (Windows: use `set` instead of `export`):
   `export DB_USER=root DB_PASSWORD=your_password`
5. Run: `python app.py`
6. Open http://127.0.0.1:5000

## Booking flow
Discover a business, tap Book now, pick a date (live availability is shown), confirm, and get a reference code like MNG-A1B2C3. The My booking tab looks it up with the phone number and allows cancelling. The server locks the business row while booking, so two people cannot take the last place at the same time.

If you ran the earlier schema, run `DROP DATABASE mangaluru_tourism;` first and then load `schema.sql` again, because it now adds `daily_capacity` and the `bookings` table.

## Food places
Food listings use a table reservation: the dialog asks for a time slot (11:00 to 21:30, every 30 minutes) and capacity is counted per slot. Other categories are counted per day. `daily_capacity` is the number of guests allowed per day, or per slot for Food.

## Structure
- `app.py` Flask routes and JSON API (`/api/categories`, `/api/businesses`, `/api/availability`, `/api/bookings`)
- `schema.sql` tables `categories` and `businesses`, plus sample data
- `templates/index.html` page
- `static/style.css`, `static/script.js` styling and browser logic
