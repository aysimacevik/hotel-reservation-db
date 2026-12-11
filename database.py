import sqlite3


def create_database():
    # Creates hotel.db if it does not exist
    conn = sqlite3.connect('hotel.db')
    conn.execute("PRAGMA foreign_keys = ON")  # enforce foreign keys in SQLite
    cursor = conn.cursor()

    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS Hotels (
            hotel_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            city TEXT NOT NULL,
            address TEXT
        );

        CREATE TABLE IF NOT EXISTS Rooms (
            room_id INTEGER PRIMARY KEY AUTOINCREMENT,
            hotel_id INTEGER NOT NULL,
            room_number TEXT NOT NULL,
            room_type TEXT NOT NULL CHECK (room_type IN ('Single', 'Double', 'Suite')),
            price REAL NOT NULL CHECK (price > 0),
            status TEXT NOT NULL DEFAULT 'Available' CHECK (status IN ('Available', 'Booked')),
            UNIQUE (hotel_id, room_number),
            FOREIGN KEY (hotel_id) REFERENCES Hotels(hotel_id)
        );

        CREATE TABLE IF NOT EXISTS Customers (
            customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            phone TEXT,
            email TEXT
        );

        CREATE TABLE IF NOT EXISTS Reservations (
            reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            check_in_date TEXT NOT NULL,
            check_out_date TEXT NOT NULL,
            total_price REAL,
            status TEXT NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Completed', 'Cancelled')),
            CHECK (check_out_date > check_in_date),
            FOREIGN KEY (customer_id) REFERENCES Customers(customer_id),
            FOREIGN KEY (room_id) REFERENCES Rooms(room_id)
        );

        CREATE TABLE IF NOT EXISTS Payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation_id INTEGER NOT NULL,
            amount REAL NOT NULL CHECK (amount > 0),
            payment_date TEXT NOT NULL,
            payment_method TEXT CHECK (payment_method IN ('Cash', 'Credit Card', 'Bank Transfer')),
            FOREIGN KEY (reservation_id) REFERENCES Reservations(reservation_id)
        );
    ''')

    # Sample data
    cursor.executescript('''
        INSERT OR IGNORE INTO Hotels (hotel_id, name, city, address) VALUES
            (1, 'Grand Palace Hotel', 'Gaziantep', 'Şehitkamil'),
            (2, 'Zeugma Boutique Hotel', 'Gaziantep', 'Şahinbey');

        INSERT OR IGNORE INTO Rooms (room_id, hotel_id, room_number, room_type, price, status) VALUES
            (1, 1, '101', 'Single', 1200.0, 'Available'),
            (2, 1, '102', 'Double', 2000.0, 'Booked'),
            (3, 1, '201', 'Suite',  3500.0, 'Available'),
            (4, 2, '101', 'Single', 1000.0, 'Available'),
            (5, 2, '102', 'Double', 1800.0, 'Available'),
            (6, 2, '201', 'Suite',  3000.0, 'Available');

        INSERT OR IGNORE INTO Customers (customer_id, first_name, last_name, phone, email) VALUES
            (1, 'Ahmet', 'Yılmaz', '5551234567', 'ahmet@example.com'),
            (2, 'Elif', 'Demir', '5552345678', 'elif@example.com'),
            (3, 'Mehmet', 'Kaya', '5553456789', 'mehmet@example.com'),
            (4, 'Zeynep', 'Arslan', '5554567890', 'zeynep@example.com');

        INSERT OR IGNORE INTO Reservations
            (reservation_id, customer_id, room_id, check_in_date, check_out_date, total_price, status) VALUES
            (1, 1, 2, '2026-12-20', '2026-12-23', 6000.0, 'Active'),
            (2, 2, 4, '2026-11-10', '2026-11-12', 2000.0, 'Completed');

        INSERT OR IGNORE INTO Payments (payment_id, reservation_id, amount, payment_date, payment_method) VALUES
            (1, 1, 2000.0, '2026-12-01', 'Credit Card'),
            (2, 2, 2000.0, '2026-11-12', 'Cash');
    ''')

    conn.commit()
    conn.close()
    print("Database, tables and sample data created successfully.")


if __name__ == '__main__':
    create_database()