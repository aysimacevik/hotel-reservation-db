import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, timedelta

# Page Configuration
st.set_page_config(page_title="Hotel Reservation System", page_icon="🏨", layout="wide")

st.title("🏨 Hotel Reservation Management Panel")
st.write("Manage rooms, customers, reservations and payments.")

MAX_NIGHTS = 30


def get_connection():
    conn = sqlite3.connect('hotel.db')
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


menu = st.sidebar.selectbox(
    "Select Menu",
    [
        "Room List & Availability",
        "Make Reservation",
        "Manage Reservations",
        "Payments",
        "Customer List",
        "Add Customer",
        "Advanced Reports & Queries",
    ],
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
    st.dataframe(df_rooms, use_container_width=True)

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
        selected_customer = st.selectbox("Select Customer", customers_df['full_name'])
        selected_room = st.selectbox("Select Available Room", rooms_df['room_info'])

        check_in = st.date_input("Check-in Date", date.today(), min_value=date.today())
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
    st.dataframe(df_customers, use_container_width=True)

# ---------------------------------------------------------------
elif menu == "Add Customer":
    st.subheader("➕ Register New Customer")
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
    st.dataframe(df1, use_container_width=True)

    st.markdown("### 2. Room Price and Occupancy by Room Type (GROUP BY)")
    df2 = pd.read_sql("""
        SELECT room_type, COUNT(*) AS Room_Count, AVG(price) AS Average_Price,
               SUM(CASE WHEN status = 'Booked' THEN 1 ELSE 0 END) AS Booked_Rooms
        FROM Rooms
        GROUP BY room_type
    """, conn)
    st.dataframe(df2, use_container_width=True)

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
    st.dataframe(df3, use_container_width=True)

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
    st.dataframe(df4, use_container_width=True)

conn.close()