# EventHub API

EventHub is a RESTful backend API built with Django and Django REST Framework (DRF) for managing events, seat inventory, and attendee reservations.

## How to Run the Project

1. **Clone the repository and navigate to the project root:**
   ```bash
   cd eventhub
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # macOS / Linux
   source venv/bin/activate
   # Windows
   venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Apply database migrations:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Start the development server:**
   ```bash
   python manage.py runserver
   ```
   The API will be available at `http://127.0.0.1:8000/api/`.

---

## API Endpoints

### Event Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/events/` | List all events (ordered by `date`). Supports optional query filters `?status=upcoming` and `?venue=bangalore` (case-insensitive partial match). |
| `POST` | `/api/events/` | Create a new event. Validates that `available_seats` does not exceed `total_seats`. |
| `GET` | `/api/events/{id}/` | Retrieve details of a single event, including its active `reservations_count`. |
| `PUT` / `PATCH` | `/api/events/{id}/` | Update an existing event (full or partial update). |
| `DELETE` | `/api/events/{id}/` | Delete an event and cascade-delete its associated reservations. |

### Reservation Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/reservations/` | List all reservations (newest first). Supports optional query filter `?event_id={id}`. |
| `POST` | `/api/reservations/` | Book seats for an `upcoming` or `ongoing` event. Validates seat availability and deducts `seats_reserved` from the event's `available_seats`. |
| `GET` | `/api/reservations/{id}/` | Retrieve details of a specific reservation. |
| `PUT` / `PATCH` | `/api/reservations/{id}/` | Update reservation attendee details. |
| `DELETE` | `/api/reservations/{id}/` | Delete a reservation record. |
| `POST` | `/api/reservations/{id}/cancel/` | Cancel a confirmed reservation, set its status to `cancelled`, and restore its `seats_reserved` back to the parent event's `available_seats`. Returns `400 Bad Request` if already cancelled. |

---

## Key Design Decision

### Soft Cancellation via Dedicated `POST /api/reservations/{id}/cancel/` Action Instead of `DELETE`

**Decision:** Rather than deleting `Reservation` rows when a user cancels a booking (or allowing clients to directly edit the `status` field via `PATCH`), `status` is marked as read-only on `ReservationSerializer` and cancellations are routed exclusively through a custom `@action` endpoint (`POST /api/reservations/{id}/cancel/`).

**Why:**
1. **Inventory Integrity:** Making `status` read-only prevents clients from arbitrarily flipping a reservation between `confirmed` and `cancelled` via `PATCH` without adjusting `event.available_seats`. Routing cancellations through the `cancel` action guarantees that seat restoration (`available_seats += seats_reserved`) happens atomically in application logic alongside the status transition, and guards against double-refunding seats if `cancel` is called twice.
2. **Audit History:** Preserving cancelled records with `status='cancelled'` retains an audit trail of booking activity while `EventSerializer.get_reservations_count` filters specifically for `status='confirmed'` so active booking metrics remain accurate.