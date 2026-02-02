from fastapi import FastAPI, HTTPException, Path, Body, Query
from pydantic import BaseModel, Field
from typing import Literal, Optional, List, Dict, Annotated
import json

app = FastAPI()

def load_data(filename: str):
    try:
        with open(filename, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_data(filename: str, data: dict):
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)
@app.get("/")
async def root():
    return {"message": "not saying hello to World"}



class Client(BaseModel):
    client_id: Annotated[str, Field(pattern=r"^CLT-\d{5}$", description="format:CLT-12345 ")]
    tier: Annotated[str, Field(pattern= r"^(gold|silver|bronze)")]
    contract_value: Annotated[float, Field(gt=0, description="Value must be positive")]
    contact_email:  Annotated[str, Field(pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$", min_length=3, description="Format: abc@gmail.com")]

class Driver(BaseModel):
    license_id: Annotated[str, Field(pattern= r"^LIC-[A-Z]{2}-\d{4}$", description="format:LIC-XX-12345 ")]
    years_experience:Annotated[int, Field(ge=1)]
    qualifications: List[str]
    is_active: bool= True

class Vehicle(BaseModel):
    vin: Annotated[str, Field(pattern=r"^[A-HJ-NPR-Z0-9]{17}$",)]
    type: Literal["truck", "ship", "cargo plane"]
    fuel_capacity: Optional[float]
    current_driver_id: Optional[str]

class Warehouse(BaseModel):
    code:Annotated[str, Field(pattern= r"^WH-[A-Z]{2}-[A-Z]{2}-\d{3}$", description="format:WH-US-NY-001 (WH, Country, State, ID). ")]
    capacity: int
    current_stock: int
    sections: Dict[str, int]

class Shipment(BaseModel):
    tracking_num: Annotated[str, Field(pattern= r"^TRK-\d{10}$", description="format:TRK-1234567890")]
    weight: float
    status: Literal["Pending", "In-Transit", "Delivered", "Held-Customs"]
    priority: Annotated[int, Field(description="1 is standard, 5 is urgent",)]

@app.get("/shipments/priority")
def get_shipments(
    min_weight: Optional[float] = Query(None),
    status: Optional[str] = None,
    sort_by: str = Query(...)
):
    shipments = load_data("shipments.json")

    if min_weight:
        shipments = [s for s in shipments if s["weight"] > min_weight]

    if status:
        shipments = [s for s in shipments if s["status"] == status]

    return sorted(shipments, key=lambda x: x[sort_by])

@app.get("/drivers/available")
def get_available_drivers(qualification: Optional[str] = None):
    """
    Get all active drivers, optionally filtered by a qualification.
    """
    drivers = load_data("drivers.json")
    
    # Filter drivers who are active
    active_drivers = [d for d in drivers.get("drivers", []) if d["is_active"]]
    
    if qualification:
        # Check if the qualification exists in the driver's list
        return [d for d in active_drivers if qualification in d["qualifications"]]
    
    return active_drivers
#list comprehension
#list can have multiple values
@app.post("/clients")
def add_clients(client: Client):
    """
    Add a new client to the system.
    Raises an error if the client ID already exists.
    """
    data = load_data("clients.json")
    
    # Ensure "clients" key exists
    if "clients" not in data:
        data["clients"] = []
        
    clients = data["clients"]
    
    # Check if client_id already exists
    if any(c["client_id"] == client.client_id for c in clients):
        raise HTTPException(400, detail="Client ID already exists")

    # Add the new client
    data["clients"].append(client.dict())
    save_data("clients.json", data)

    return {"message": "Client added successfully"}

@app.post("/vehicle/create")
def create_vehicle(vehicle: Vehicle):
    data = load_data("vehicles.json")
    
    # Handle dictionary structure
    if "vehicle" not in data:
        data["vehicle"] = []
    
    vehicles = data["vehicle"]

    if vehicle.type == "cargo plane" and vehicle.fuel_capacity is None:
        raise HTTPException(400, "Fuel capacity required")

    vehicles.append(vehicle.dict())
    save_data("vehicles.json", data)

    return vehicle
@app.post("/shipment/dispatch")
def dispatch(data: Dict[str, str]):
    shipments = load_data("shipments.json")
    vehicles = load_data("vehicles.json")

    for s in shipments:
        if s["tracking_num"] == data["tracking_num"]:
            for v in vehicles:
                if v["vin"] == data["vehicle_vin"]:
                    if s["weight"] > 10000 and v["type"] == "Truck":
                        raise HTTPException(400, "Too heavy for truck")

                    s["status"] = "In-Transit"
                    save_data("shipments.json", shipments)
                    return {"message": "Dispatched"}

    raise HTTPException(404, "Not found")

@app.patch("/warehouse/{code}/stock")
def update_stock(code: str, data: Dict[str, int]):
    warehouses = load_data("warehouses.json")

    for w in warehouses:
        new_stock = w["current_stock"] + data["change_amount"]

        if new_stock > w["capacity"]:
            raise HTTPException(400, "Warehouse Overflow")
        if new_stock < 0:
            raise HTTPException(400, "Negative Stock")

        w["current_stock"] = new_stock
        save_data("warehouses.json", warehouses)
        return w

    raise HTTPException(404, "Warehouse not found")
@app.patch("/driver/{license_id}/certify")
def update_skills(license_id: str, data: dict = Body(...)):
    """
    Update the skills/qualifications of a driver.
    Expects "qualifications" in the body.
    """
    drivers_data = load_data("drivers.json")
    if "drivers" not in drivers_data:
        raise HTTPException(404, "No drivers found")
        
    drivers_list = drivers_data["drivers"]
    
    found = False
    for driver in drivers_list:
        if driver["license_id"] == license_id:
            # Update qualifications if provided, else keep existing
            new_qualifications = data.get("qualifications")
            if new_qualifications is not None:
                driver["qualifications"] = new_qualifications
            found = True
            break
            
    if not found:
        raise HTTPException(400, detail="Driver not found")
        
    save_data("drivers.json", drivers_data)
    return {"message": "Skills successfully updated"}

@app.delete("/shipment/{tracking_num}")
def delete_shipment(tracking_num: str):
    shipments = load_data("shipments.json")

    for s in shipments:
        if s["tracking_num"] == tracking_num:
            if s["status"] != "Pending":
                raise HTTPException(400, "Cannot delete")

            shipments.remove(s)
            save_data("shipments.json", shipments)
            return {"message": "Deleted"}

    raise HTTPException(404, "Not found")

