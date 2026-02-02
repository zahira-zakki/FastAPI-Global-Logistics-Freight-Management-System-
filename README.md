# FastAPI-Global-Logistics-Freight-Management-System-
system that manages International Shipments, Fleet Vehicles, Drivers, Warehouses, and Corporate Clients. The data must be strictly validated (e.g., VIN numbers, Container IDs), and the API must support complex filtering (e.g., "Find all idle trucks in New York").


#Phase 1: Advanced Pydantic Modeling (The "Brain")
You must define 5 classes using pydantic, Annotated, Field, and regex patterns.
1.	Client:
○	client_id: Must match format CLT-12345 (Regex: ^CLT-\d{5}$).
○	tier: Literal options: "Gold", "Silver", "Bronze".
○	contract_value: Float, must be positive.
○	contact_email: Standard email regex.
2.	Driver:
○	license_id: Format LIC-XX-9999 (Two uppercase letters, hyphen, 4 digits).
○	years_experience: Integer, minimum 1.
○	qualifications: List of Strings (e.g., ["Hazmat", "Heavy Load"]).
○	is_active: Boolean (default True).
3.	Vehicle:
○	vin: 17-character alphanumeric string (Regex: ^[A-HJ-NPR-Z0-9]{17}$).
○	type: Enum or Literal: "Truck", "Ship", "Cargo Plane".
○	fuel_capacity: Optional Float.
○	current_driver_id: Optional String (Links to a Driver).
4.	Warehouse:
○	code: Format WH-US-NY-001 (WH, Country, State, ID).
○	capacity: Integer (Max containers it can hold).
○	current_stock: Integer (Must not exceed capacity).
○	sections: Dictionary Dict[str, int] (e.g., {"ColdStorage": 50, "General": 200}).
5.	Shipment (The most complex):
○	tracking_num: Format TRK-1234567890 (TRK followed by 10 digits).
○	weight: Float (kg).
○	status: Literal "Pending", "In-Transit", "Delivered", "Held-Customs".
○	priority: Integer (1-5), annotated with description="1 is standard, 5 is urgent".
________________________________________
#Phase 2: The Endpoints (The "Actions")
Implement the following endpoints. Each must handle HTTPException (400, 404) gracefully.
A. GET (Query Parameters & Sorting)
1.	GET /shipments/priority:
○	Query Params:
■	min_weight: (Optional) Filter shipments heavier than this.
■	status: (Optional) Filter by status.
■	sort_by: (Required) Enum: "weight" or "priority".
○	Logic: Filter the list, then sort it based on the sort_by param.
2.	GET /drivers/available:
○	Query Params: qualification (str).
○	Logic: Return drivers who have the specific qualification AND is_active=True.
B. POST (Creation & Logic Validation)
3.	POST /vehicle/create:
○	Body: Vehicle model.
○	Logic: Check if VIN already exists. If type is "Cargo Plane", fuel_capacity is mandatory (raise 400 if missing).
4.	POST /shipment/dispatch:
○	Body: JSON containing {"tracking_num": "...", "vehicle_vin": "..."}.
○	Logic:
■	Find the shipment.
■	Find the vehicle.
■	Constraint: If Shipment weight > 10,000kg, it cannot go on a "Truck". Raise 400.
C. PUT (Full Resource Update)
5.	PUT /client/{client_id}:
○	Path: Client ID.
○	Body: Full Client object.
○	Logic: Update the entire client record. If the tier is downgraded from "Gold" to "Bronze", ensure contract_value is less than 1000.
D. PATCH (Partial Update)
6.	PATCH /warehouse/{code}/stock:
○	Body: JSON {"change_amount": 50} (Can be positive or negative).
○	Logic:
■	Add/Subtract from current_stock.
■	Error: If new stock > capacity, raise 400 "Warehouse Overflow".
■	Error: If new stock < 0, raise 400 "Negative Stock Error".
7.	PATCH /driver/{license_id}/certify:
○	Body: JSON {"new_qualification": "Hazmat"}.
○	Logic: Append the new skill to the driver's list.
E. DELETE (Removal with Conditions)
8.	DELETE /shipment/{tracking_num}:
○	Logic: You can ONLY delete a shipment if its status is "Pending".
○	Error: If status is "In-Transit", raise 400 "Cannot delete moving cargo".
________________________________________
#Technical Checklist for Assessment
●	Files: Use json.load() and json.dump() for persistence.
●	Validation: Regex checks for IDs (VIN, License, Tracking).
●	Safety: Handle KeyError or IndexError if data is missing.
●	Typing: Use List, Dict, Optional, Annotated correctly.
●	Status Codes: Ensure 201 for Creates, 200 for OK, 404 for Not Found, 400 for Bad Logic.

