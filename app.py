import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, timedelta

# Page Configuration
st.set_page_config(page_title="Hotel Reservation System", page_icon="🏨", layout="wide")

MAX_NIGHTS = 30

# ---------------------------------------------------------------
# Styling (visual only)
# ---------------------------------------------------------------
st.markdown("""
<style>
    #MainMenu, footer {visibility: hidden;}
    .block-container {padding-top: 2rem; max-width: 1200px;}

    .hero {
        background: linear-gradient(120deg, #0F2A43 0%, #0F766E 100%);
        padding: 28px 34px;
        border-radius: 16px;
        margin-bottom: 26px;
        box-shadow: 0 6px 18px rgba(15, 42, 67, 0.18);
    }
    .hero h1 {color: #FFFFFF; margin: 0; font-size: 2.1rem; padding: 0;}
    .hero p {color: #CDE7E4; margin: 6px 0 0 0; font-size: 1.02rem;}

    h2, h3 {color: #0F2A43;}

    section[data-testid="stSidebar"] {border-right: 1px solid #E3E8EF;}

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF;
        border-radius: 14px;
    }

    .stButton > button {
        border-radius: 10px;
        padding: 0.55rem 1.4rem;
        font-weight: 600;
        border: none;
        background: #0F766E;
        color: #FFFFFF;
        transition: all 0.15s ease;
    }
    .stButton > button:hover {
        background: #0B5C56;
        color: #FFFFFF;
        transform: translateY(-1px);
        box-shadow: 0 4px 10px rgba(15, 118, 110, 0.3);
    }

    div[data-testid="stDataFrame"] {
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(15, 42, 67, 0.08);
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <h1>🏨 Hotel Reservation Management Panel</h1>
    <p>Manage rooms, customers, reservations and payments.</p>
</div>
""", unsafe_allow_html=True)


def color_status(val):
    colors = {
        "Available": "background-color: #D1FAE5; color: #065F46; font-weight: 600;",
        "Booked": "background-color: #FEE2E2; color: #991B1B; font-weight: 600;",
        "Active": "background-color: #DBEAFE; color: #1E40AF; font-weight: 600;",
        "Completed": "background-color: #D1FAE5; color: #065F46; font-weight: 600;",
        "Cancelled": "background-color: #E5E7EB; color: #4B5563; font-weight: 600;",
    }
    return colors.get(val, "")


def get_connection():
    conn = sqlite3.connect('hotel.db')
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


MENU_ICONS = {
    "Room List & Availability": "🛏️  Room List & Availability",
    "Make Reservation": "📝  Make Reservation",
    "Manage Reservations": "🔄  Manage Reservations",
    "Payments": "💳  Payments",
    "Customer List": "👥  Customer List",
    "Add Customer": "➕  Add Customer",
    "Advanced Reports & Queries": "📊  Advanced Reports & Queries",
}

st.sidebar.markdown("## 🏨 Hotel Panel")
menu = st.sidebar.radio(
    "Select Menu",
    list(MENU_ICONS.keys()),
    format_func=lambda m: MENU_ICONS[m],
)

conn = get_connection()

# ---------------------------------------------------------------
if menu == "Room List & Availability":
    st.subheader("🛏️ Hotel Rooms")
    df_rooms = pd.read_sql("""
        SELECT r.room_id, h.name AS hotel, r.room_number, r.room_type, r.price, r.status
        FROM Rooms r
        JOIN Hotels h ON r.hotel_id = h.hotel_id
        ORDER BY h.name, r.room_number
    """, conn)
    st.dataframe(
        df_rooms.style.map(color_status, subset=["status"]).format({"price": "{:,.2f}"}),
        width="stretch",
        hide_index=True,
    )

# ---------------------------------------------------------------
elif menu == "Make Reservation":
    st.subheader("📝 Create New Reservation")

    customers_df = pd.read_sql("""
        SELECT customer_id, customer_id || ' - ' || first_name || ' ' || last_name AS full_name
        FROM Customers
    """, conn)
    rooms_df = pd.read_sql("""
        SELECT r.room_id, r.price,
               h.name || ' - Room ' || r.room_number || ' - ' || r.room_type
               || ' ($' || r.price || ' / night)' AS room_info
        FROM Rooms r
        JOIN Hotels h ON r.hotel_id = h.hotel_id
        WHERE r.status = 'Available'
    """, conn)

    if not customers_df.empty and not rooms_df.empty:
        with st.container(border=True):
            selected_customer = st.selectbox("Select Customer", customers_df['full_name'])
            selected_room = st.selectbox("Select Available Room", rooms_df['room_info'])

            col_a, col_b = st.columns(2)
            with col_a:
                check_in = st.date_input("Check-in Date", date.today(), min_value=date.today())
            with col_b:
                check_out = st.date_input(
                    "Check-out Date",
                    check_in + timedelta(days=1),
                    min_value=check_in + timedelta(days=1),
                )

            nights = (check_out - check_in).days
            room_row = rooms_df[rooms_df['room_info'] == selected_room].iloc[0]
            if 0 < nights <= MAX_NIGHTS:
                st.info(f"Nights: {nights} | Total price: ${nights * room_row['price']:.2f}")
            elif nights > MAX_NIGHTS:
                st.warning(f"Maximum stay is {MAX_NIGHTS} nights. You selected {nights}.")

            if st.button("Confirm Reservation"):
                if nights <= 0:
                    st.error("Check-out date must be after the check-in date.")
                elif nights > MAX_NIGHTS:
                    st.error(f"Maximum stay is {MAX_NIGHTS} nights.")
                else:
                    cust_id = int(customers_df[customers_df['full_name'] == selected_customer].iloc[0]['customer_id'])
                    room_id = int(room_row['room_id'])
                    total_price = float(nights * room_row['price'])

                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO Reservations (customer_id, room_id, check_in_date, check_out_date, total_price, status)
                        VALUES (?, ?, ?, ?, ?, 'Active')
                    """, (cust_id, room_id, str(check_in), str(check_out), total_price))
                    cursor.execute("UPDATE Rooms SET status='Booked' WHERE room_id = ?", (room_id,))
                    conn.commit()
                    st.success("Reservation created! Room status updated to Booked.")
    else:
        st.warning("No registered customers or available rooms left in the system!")

# ---------------------------------------------------------------
elif menu == "Manage Reservations":
    st.subheader("🔄 Complete or Cancel a Reservation")

    active_df = pd.read_sql("""
        SELECT r.reservation_id, r.room_id,
               '#' || r.reservation_id || ' - ' || c.first_name || ' ' || c.last_name
               || ' - Room ' || ro.room_number AS label
        FROM Reservations r
        JOIN Customers c ON r.customer_id = c.customer_id
        JOIN Rooms ro ON r.room_id = ro.room_id
        WHERE r.status = 'Active'
    """, conn)

    if active_df.empty:
        st.info("There are no active reservations.")
    else:
        with st.container(border=True):
            selected = st.selectbox("Select Active Reservation", active_df['label'])
            row = active_df[active_df['label'] == selected].iloc[0]
            res_id, room_id = int(row['reservation_id']), int(row['room_id'])

            col1, col2 = st.columns(2)
            if col1.button("Complete (Check-out)"):
                conn.execute("UPDATE Reservations SET status='Completed' WHERE reservation_id = ?", (res_id,))
                conn.execute("UPDATE Rooms SET status='Available' WHERE room_id = ?", (room_id,))
                conn.commit()
                st.success("Reservation completed. The room is available again.")
            if col2.button("Cancel Reservation"):
                conn.execute("UPDATE Reservations SET status='Cancelled' WHERE reservation_id = ?", (res_id,))
                conn.execute("UPDATE Rooms SET status='Available' WHERE room_id = ?", (room_id,))
                conn.commit()
                st.success("Reservation cancelled. The room is available again.")

# ---------------------------------------------------------------
elif menu == "Payments":
    st.subheader("💳 Record a Payment")

    res_df = pd.read_sql("""
        SELECT r.reservation_id, r.total_price,
               COALESCE(SUM(p.amount), 0) AS paid,
               '#' || r.reservation_id || ' - ' || c.first_name || ' ' || c.last_name AS label
        FROM Reservations r
        JOIN Customers c ON r.customer_id = c.customer_id
        LEFT JOIN Payments p ON r.reservation_id = p.reservation_id
        WHERE r.status != 'Cancelled'
        GROUP BY r.reservation_id, c.first_name, c.last_name, r.total_price
    """, conn)

    if res_df.empty:
        st.info("No reservations available for payment.")
    else:
        with st.container(border=True):
            selected = st.selectbox("Select Reservation", res_df['label'])
            row = res_df[res_df['label'] == selected].iloc[0]
            balance = row['total_price'] - row['paid']
            st.info(f"Total: ${row['total_price']:.2f} | Paid: ${row['paid']:.2f} | Balance: ${balance:.2f}")

            amount = st.number_input("Amount", min_value=0.01, value=100.0, step=50.0)
            method = st.selectbox("Payment Method", ["Cash", "Credit Card", "Bank Transfer"])

            if st.button("Save Payment"):
                if amount > balance:
                    st.error("Amount cannot be greater than the remaining balance.")
                else:
                    conn.execute("""
                        INSERT INTO Payments (reservation_id, amount, payment_date, payment_method)
                        VALUES (?, ?, ?, ?)
                    """, (int(row['reservation_id']), float(amount), str(date.today()), method))
                    conn.commit()
                    st.success("Payment saved.")

# ---------------------------------------------------------------
elif menu == "Customer List":
    st.subheader("👥 Registered Customers")
    df_customers = pd.read_sql("SELECT * FROM Customers", conn)
    st.dataframe(df_customers, width="stretch", hide_index=True)

# ---------------------------------------------------------------
elif menu == "Add Customer":
    st.subheader("➕ Register New Customer")
    with st.container(border=True):
        first_name = st.text_input("First Name")
        last_name = st.text_input("Last Name")
        phone = st.text_input("Phone")
        email = st.text_input("Email")

        if st.button("Save Customer"):
            if not first_name.strip() or not last_name.strip():
                st.error("First name and last name are required.")
            else:
                conn.execute(
                    "INSERT INTO Customers (first_name, last_name, phone, email) VALUES (?, ?, ?, ?)",
                    (first_name.strip(), last_name.strip(), phone.strip(), email.strip()),
                )
                conn.commit()
                st.success("Customer registered.")

# ---------------------------------------------------------------
elif menu == "Advanced Reports & Queries":
    st.subheader("📊 SQL Queries & Reports")

    st.markdown("### 1. Detailed Reservation List (multi-table JOIN)")
    df1 = pd.read_sql("""
        SELECT r.reservation_id, c.first_name || ' ' || c.last_name AS Customer,
               h.name AS Hotel, ro.room_number, ro.room_type,
               r.check_in_date, r.check_out_date, r.total_price, r.status
        FROM Reservations r
        JOIN Customers c ON r.customer_id = c.customer_id
        JOIN Rooms ro ON r.room_id = ro.room_id
        JOIN Hotels h ON ro.hotel_id = h.hotel_id
    """, conn)
    st.dataframe(
        df1.style.map(color_status, subset=["status"]).format({"total_price": "{:,.2f}"}),
        width="stretch",
        hide_index=True,
    )

    st.markdown("### 2. Room Price and Occupancy by Room Type (GROUP BY)")
    df2 = pd.read_sql("""
        SELECT room_type, COUNT(*) AS Room_Count, AVG(price) AS Average_Price,
               SUM(CASE WHEN status = 'Booked' THEN 1 ELSE 0 END) AS Booked_Rooms
        FROM Rooms
        GROUP BY room_type
    """, conn)
    st.dataframe(df2, width="stretch", hide_index=True)

    st.markdown("### 3. Payment Status per Reservation (LEFT JOIN + GROUP BY)")
    df3 = pd.read_sql("""
        SELECT r.reservation_id, c.first_name || ' ' || c.last_name AS Customer,
               r.total_price, COALESCE(SUM(p.amount), 0) AS Total_Paid,
               r.total_price - COALESCE(SUM(p.amount), 0) AS Balance
        FROM Reservations r
        JOIN Customers c ON r.customer_id = c.customer_id
        LEFT JOIN Payments p ON r.reservation_id = p.reservation_id
        WHERE r.status != 'Cancelled'
        GROUP BY r.reservation_id, c.first_name, c.last_name, r.total_price
    """, conn)
    st.dataframe(df3, width="stretch", hide_index=True)

    st.markdown("### 4. Reservations and Booked Value per Hotel (GROUP BY + HAVING)")
    df4 = pd.read_sql("""
        SELECT h.name AS Hotel, COUNT(r.reservation_id) AS Reservation_Count,
               SUM(r.total_price) AS Total_Booked_Value
        FROM Hotels h
        JOIN Rooms ro ON h.hotel_id = ro.hotel_id
        JOIN Reservations r ON ro.room_id = r.room_id
        WHERE r.status != 'Cancelled'
        GROUP BY h.hotel_id, h.name
        HAVING SUM(r.total_price) > 0
    """, conn)
    st.dataframe(df4, width="stretch", hide_index=True)

conn.close()