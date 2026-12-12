# 🏨 Hotel Reservation Management System

A hotel reservation and management application developed for a Database Management Systems course (Topic 4: Hotel Reservation Database).

## 🚀 Technologies Used
* **Python** (application logic)
* **Streamlit** (web interface)
* **SQLite** (relational database)
* **Pandas** (data analysis and tables)

## ✨ Features
* Room listing with real-time availability
* Customer registration
* Reservation creation with automatic price calculation
* Reservation completion and cancellation (room status updates automatically)
* Payment recording with balance tracking
* SQL reports using multi-table **JOIN**, **GROUP BY**, **HAVING** and **LEFT JOIN**

## ⚙️ Installation & Running

1. Clone the repository:
   ```bash
   git clone https://github.com/aysimacevik/hotel-reservation-db.git
   cd hotel-reservation-db
   ```
2. Install the dependencies:
   ```bash
   pip install streamlit pandas
   ```
3. Create the database with sample data:
   ```bash
   python database.py
   ```
4. Start the application:
   ```bash
   streamlit run app.py
   ```

## 🗂️ Database Schema
`Hotels` → `Rooms` → `Reservations` ← `Customers`, and `Reservations` → `Payments`.

### ER Diagram
![ER Diagram](docs/er_diagram.png)

### EER Diagram
![EER Diagram](docs/eer_diagram.png)