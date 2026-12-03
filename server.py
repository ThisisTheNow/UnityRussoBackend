#The START OF YET ANOTHER BACKEND PROJECTTTT
#Is THis WORKING
import os
import random

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime
from zoneinfo import ZoneInfo


load_dotenv(override=True)
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set")

app = FastAPI()
class EmployeeRequest(BaseModel):
    EmployeeID: str

class OrderRequestItems(BaseModel):
    Item_id: int
    qty: int

class OrderRequest(BaseModel):
    EmployeeID: int
    TableNo: int
    items: list[OrderRequestItems]

class OutOfStock(BaseModel):
    Item_id: int
    ItemName: str
    stock:int
    requestedQty: int
class OrderResponse(BaseModel):
    success:bool
    outOfStock: list[OutOfStock]
    orderNo: int
    timestamp: str


class fetchOrder(BaseModel):
    orderNo : int

class OrderItem(BaseModel):
    itemId:int
    qty:int
    itemName:str

class fetchOrderResponse(BaseModel):
    orderNo:int
    tableNo:int
    createdAt:str
    waiter:str
    status:str
    netPrice: float
    content : list[OrderItem]


class ChangeStatus(BaseModel):
    orderNo: int
    statusChangeTo : str

class ChangeStatusResponse(BaseModel):
    success: bool
    reason: str

class PayForOrder(BaseModel):
    orderNo: int
    tip : float

class PaymentItemRow(BaseModel):
    itemName : str
    qty: int
    rowTotal:float

class PayForOrderResponse(BaseModel):
    success: bool
    orderNo: int
    tableNo: int
    netPrice : float
    totalPrice: float
    taxPrice:float
    tipPrice: float
    paidAt:str
    content : list[PaymentItemRow]
    reason: str




@app.get("/")
def root():
    return {"message": "Backend is running"}

@app.get("/test-database")
def test_db():
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM russo.employees;")
            result = cur.fetchall()

    return {"database_result": result}

@app.get("/employees")
def get_employees():
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM russo.employees ORDER BY "EmployeeID" ASC;')
            raw_result = cur.fetchall()
            results = []
            for row in raw_result:
                employeeCode = row[3].upper()
                
                employee = {
                    "EmployeeID": row[0],
                    "FirstName": row[1],
                    "LastName": row[2],
                    "EmployeeCode": employeeCode,
                    "Occupation": row[4]
                }
                results.append(employee)

    return {"formatted_results": results}

@app.post("/fetch-employee-data")
def fetch_employee_data(request: EmployeeRequest):
    
    
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM russo.employees WHERE "EmployeeID" = %s;', (request.EmployeeID,))
            result = cur.fetchone()
            if result:
                employee_data = {
                    "EmployeeID": result[0],
                    "FirstName": result[1],
                    "LastName": result[2],
                    "EmployeeCode": result[3],
                    "Occupation": result[4]
                }
                return {"employee_data": employee_data}
    return {"error": "Employee not found"}

@app.get("/menu")
def fetch_menu_items():
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM russo.menu;')
            rawResult = cur.fetchall()
            results = []
            for row in rawResult:
                item = {
                    "ItemId" : row[0],
                    "ItemName" : row[1],
                    "priceGBP" : row[2],
                    "Stock" : row[3],
                    "type" : row[4]
                }
                results.append(item)
    return{"Menu": results}

@app.post("/new-order")
def new_order(request: OrderRequest):
    
    items = request.items
    outOfStock = []
    menu = []
    canProceed = True
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM russo.menu;')
            rawResults = cur.fetchall()
            
            for row in rawResults:
                item = {
                    "ItemId" : row[0],
                    "ItemName" : row[1],
                    "priceGBP" : row[2],
                    "Stock" : row[3] 
                }
                menu.append(item)
    for orderItem in items:
        for item in menu:
            if item["ItemId"] == orderItem.Item_id:
                if item["Stock"] < orderItem.qty:
                    outOfStock.append(OutOfStock(Item_id = orderItem.Item_id,ItemName = item["ItemName"],stock = item["Stock"],requestedQty=orderItem.qty))
                    canProceed = False
    if canProceed:
        orderNo = 0
        timestamp = ""
        net_price = 0
        with psycopg.connect(DATABASE_URL) as conn:
            with conn.cursor() as cur:
                cur.execute('INSERT INTO russo.orders ("TableNo","Waiter") VALUES (%s,%s) RETURNING "OrderNo","Order_Time"',(request.TableNo,request.EmployeeID))
                results = cur.fetchone()
                orderNo = results[0]
                timestamp = str(results[1])
                for i in items:
                    cur.execute('INSERT INTO russo.order_items ("OrderNo","Item_id","quantity") VALUES (%s,%s,%s)',(orderNo, i.Item_id,i.qty))
                    
                for i in items:
                    for j in menu:
                        if i.Item_id == j["ItemId"]:
                            cur.execute('UPDATE russo.menu SET "Stock" = %s WHERE "ItemId" = %s;',(j["Stock"]-i.qty , i.Item_id))
                            net_price += i.qty * j["priceGBP"]
                cur.execute('UPDATE russo.orders SET "net_price" = %s WHERE "OrderNo" = %s;',(net_price,orderNo))
                
        return OrderResponse(success=True,outOfStock=[],orderNo=orderNo,timestamp=timestamp)
        
    else:
        
        return OrderResponse(success=False,outOfStock=outOfStock,orderNo=0,timestamp="")
    


@app.get("/get-orders")
def get_orders():
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM russo.orders ORDER BY "Order_Time" DESC;')
            rawResults = cur.fetchall()
            results = []
            for row in rawResults:
                order = {
                     "orderNo": row[0],
                     "tableNo" : row[1],
                     "ordered_At" : row[2],
                     "waiter" : row[3],
                     "status" : row[4],
                     "netPrice" : row[5],
                     "totalPrice":row[6],
                     "paidAt":row[8]
                }
                results.append(order)
    return {"Orders":results}



@app.post("/fetch-order")
def fetch_order(request: fetchOrder):
 
    order = {}
    menu = {}
    content = []
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM russo.orders WHERE "OrderNo" = %s;',(request.orderNo,))
            x = cur.fetchone()
            cur.execute('SELECT "FirstName","LastName" FROM russo.employees WHERE "EmployeeID" = %s;',(x[3],))
            name = cur.fetchone()
            order = {
                "orderNo": x[0],
                "tableNo": x[1],
                "createAt": str(x[2]),
                "waiter": name[0] + " " + name[1],
                "status": x[4],
                "netPrice": x[5]
            }
            cur.execute('SELECT "ItemId","ItemName" FROM russo.menu')
            current_result = cur.fetchall()
            tempMenu = []
            for i in current_result:
                item ={
                    "itemId": i[0],
                    "ItemName":i[1]
                }
                tempMenu.append(item)
            for entry in tempMenu:
                menu[entry["itemId"]] = entry
            cur.execute('SELECT "Item_id","quantity" FROM russo.order_items WHERE "OrderNo" = %s',(order["orderNo"],))
            current_result = cur.fetchall()
            for row in current_result:
                content.append(OrderItem(itemId = row[0],qty = row[1],itemName=menu[row[0]]["ItemName"]))
    
    return fetchOrderResponse(orderNo=order["orderNo"] , tableNo = order["tableNo"],createdAt = order["createAt"],waiter = order["waiter"],status = order["status"],content = content,netPrice=order["netPrice"])



@app.post("/change-status")
def changeStatus(request: ChangeStatus):
    allowed_transitions = {
        "Pending" : ["Preparing","Cancelled"],
        "Preparing" : ["Served","Cancelled"],
        "Served" : ["Paid","Cancelled"],
        "Paid" : [],
        "Cancelled" : []
    }
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT "Status" FROM russo.orders WHERE "OrderNo" = %s',(request.orderNo,))
            result = cur.fetchone()
            if result is None:
                return ChangeStatusResponse(success=False,reason="Order does not exist")
            else:    
                status = result[0]
            if request.statusChangeTo == status:
                return ChangeStatusResponse(success=False,reason = "Status is already " + status)
            elif request.statusChangeTo in allowed_transitions[status]:
                cur.execute('UPDATE russo.orders SET "Status" = %s WHERE "OrderNo" = %s',(request.statusChangeTo,request.orderNo))
                return ChangeStatusResponse(success=True,reason="Status was successfully changed to " + request.statusChangeTo)
            elif request.statusChangeTo == "Delete" and (status == "Paid" or status == "Cancelled"):
                cur.execute('DELETE FROM russo.orders WHERE "OrderNo" = %s;',(request.orderNo,))
                return ChangeStatusResponse(success=True,reason="Order was successfully deleted")
            else:
                return ChangeStatusResponse(success=False,reason="Order cannot go from " + status + " to " + request.statusChangeTo)



            
@app.post("/PayForAnOrder")
def payOrder(request: PayForOrder):
    items = []
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT o."OrderNo",o."TableNo",o."Status",m."ItemName",oi."quantity",m."priceGBP",o."net_price" FROM russo.orders o JOIN russo.order_items oi ON  o."OrderNo" = oi."OrderNo" JOIN russo.menu m ON oi."Item_id" = m."ItemId" WHERE o."OrderNo" = %s',(request.orderNo,))
            result = cur.fetchall();
            if not result:
                return PayForOrderResponse(success=False,orderNo=0,tableNo=0,netPrice=0,totalPrice=0,taxPrice=0,tipPrice=0,content=[],reason="Order does not exist",paidAt="")
            
            if result[0][2] != "Served":
                return PayForOrderResponse(success=False,orderNo=result[0][0],tableNo=0,netPrice=0,totalPrice=0,taxPrice=0,tipPrice=0,content=[],reason="Cannot pay for an order that isn't served, this order is " + result[0][2],paidAt="")

            for row in result:
                rowPrice = row[4] * row[5]
                item = PaymentItemRow(itemName=row[3],qty=row[4],rowTotal=rowPrice)
                items.append(item)
            
            
            
            netprice = 0

            for row in items:
                netprice += row.rowTotal

            taxprice = netprice * 0.2
            totalprice = netprice + taxprice + request.tip
            paid_at = datetime.now(ZoneInfo("Europe/London")).strftime("%d/%m/%Y %H:%M")
            
            cur.execute('UPDATE russo.orders SET "net_price" = %s,"total_price"=%s,"tip"=%s,"Status"=%s,"paidAt" = %s WHERE "OrderNo" = %s',(netprice,totalprice,request.tip,"Paid",paid_at,request.orderNo))

            


            return PayForOrderResponse(success=True,orderNo=request.orderNo,tableNo=result[0][1],netPrice=netprice,totalPrice=totalprice,taxPrice=taxprice,tipPrice=request.tip,content=items,reason="",paidAt=paid_at)
            
            


