import os, io, csv
from datetime import date, timedelta
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func
from dotenv import load_dotenv
from .database import Base, engine, get_db, SessionLocal
from .models import User, Product, Sale, Employee, FinanceEntry, Customer, Supplier, PurchaseRequest, AuditLog, DocumentRecord
from .schemas import UserCreate, ProductCreate, SaleCreate, PurchaseCreate
from .security import hash_password, verify_password, make_token, current_user, require_roles

load_dotenv()
app = FastAPI(title="SMART ERP AI Enterprise API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("FRONTEND_ORIGINS","http://localhost:5173").split(","), allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR","./uploads"))
UPLOAD_DIR.mkdir(exist_ok=True)

def audit(db, actor, action, details=""):
    db.add(AuditLog(actor=actor, action=action, details=details))
    db.commit()

def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not db.query(User).filter_by(email=os.getenv("ADMIN_EMAIL","admin@example.com").lower()).first():
            pw = os.getenv("ADMIN_PASSWORD")
            if pw:
                db.add(User(email=os.getenv("ADMIN_EMAIL","admin@example.com").lower(), full_name="System Administrator", role="Admin", password_hash=hash_password(pw)))
        if db.query(Product).count() == 0:
            db.add_all([
                Product(sku="LAP-001",name="Laptop",category="Electronics",stock=12,reorder_level=5,unit_price=55000),
                Product(sku="MOU-001",name="Wireless Mouse",category="Electronics",stock=4,reorder_level=10,unit_price=650),
                Product(sku="CHR-001",name="Office Chair",category="Furniture",stock=18,reorder_level=6,unit_price=4200),
                Product(sku="DSK-001",name="Office Desk",category="Furniture",stock=3,reorder_level=5,unit_price=7500),
                Product(sku="PRN-001",name="Printer",category="Electronics",stock=7,reorder_level=4,unit_price=12500)])
            db.add_all([Employee(employee_code="EMP001",full_name="Aarav Sharma",department="Sales",job_title="Sales Executive"),Employee(employee_code="EMP002",full_name="Diya Rao",department="HR",job_title="HR Manager"),Employee(employee_code="EMP003",full_name="Rohan Kumar",department="Finance",job_title="Accountant")])
            db.add_all([Sale(product_name="Laptop",quantity=2,amount=110000,customer="Northwind",sold_on=date.today()-timedelta(days=20)),Sale(product_name="Mouse",quantity=10,amount=6500,customer="BlueSky",sold_on=date.today()-timedelta(days=12)),Sale(product_name="Printer",quantity=1,amount=12500,customer="Acme",sold_on=date.today()-timedelta(days=4))])
            db.add_all([FinanceEntry(description="Office rent",entry_type="Expense",amount=25000,entry_date=date.today()-timedelta(days=3)),FinanceEntry(description="Customer payment",entry_type="Income",amount=55000,entry_date=date.today()-timedelta(days=2))])
            db.add_all([Customer(name="Northwind",email="buyer@northwind.example",segment="Enterprise"),Customer(name="BlueSky",email="orders@bluesky.example",segment="SMB")])
            db.add(Supplier(name="Global Office Supplies",email="sales@supplier.example",lead_days=5))
        db.commit()
    finally: db.close()

@app.on_event("startup")
def startup(): seed()

@app.get("/api/search")
def global_search(
    q: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user)
):
    query = q.strip()

    if len(query) < 2:
        return {"results": []}

    pattern = f"%{query}%"
    results = []

    def add_result(module, title, description, record_id):
        results.append({
            "module": module,
            "title": str(title),
            "description": str(description),
            "id": record_id
        })

    # Inventory
    if user.role in ["Admin", "Inventory", "Manager"]:
        rows = db.query(Product).filter(
            (Product.name.ilike(pattern)) |
            (Product.sku.ilike(pattern)) |
            (Product.category.ilike(pattern))
        ).limit(10).all()

        for p in rows:
            add_result("Inventory", p.name, p.sku, p.id)

    # Sales
    if user.role in ["Admin", "Finance", "Sales", "Manager"]:
        rows = db.query(Sale).filter(
            (Sale.product_name.ilike(pattern)) |
            (Sale.customer.ilike(pattern))
        ).limit(10).all()

        for s in rows:
            add_result("Sales & CRM", s.product_name, s.customer, s.id)

    # HR
    if user.role in ["Admin", "HR", "Manager"]:
        rows = db.query(Employee).filter(
            (Employee.full_name.ilike(pattern)) |
            (Employee.employee_code.ilike(pattern)) |
            (Employee.department.ilike(pattern)) |
            (Employee.job_title.ilike(pattern))
        ).limit(10).all()

        for e in rows:
            add_result("HR", e.full_name, e.department, e.id)

    # Finance
    if user.role in ["Admin", "Finance", "Manager"]:
        rows = db.query(FinanceEntry).filter(
            (FinanceEntry.description.ilike(pattern)) |
            (FinanceEntry.entry_type.ilike(pattern))
        ).limit(10).all()

        for f in rows:
            add_result("Finance", f.description, f.entry_type, f.id)

    # Customers
    if user.role in ["Admin", "Sales", "Manager"]:
        rows = db.query(Customer).filter(
            (Customer.name.ilike(pattern)) |
            (Customer.email.ilike(pattern)) |
            (Customer.segment.ilike(pattern))
        ).limit(10).all()

        for c in rows:
            add_result("Sales & CRM", c.name, c.email, c.id)

    # Suppliers
    if user.role in ["Admin", "Inventory", "Manager"]:
        rows = db.query(Supplier).filter(
            (Supplier.name.ilike(pattern)) |
            (Supplier.email.ilike(pattern))
        ).limit(10).all()

        for s in rows:
            add_result("Inventory", s.name, s.email, s.id)

    # Purchase approvals
    rows = db.query(PurchaseRequest).filter(
        (PurchaseRequest.product_name.ilike(pattern)) |
        (PurchaseRequest.reason.ilike(pattern)) |
        (PurchaseRequest.status.ilike(pattern))
    ).limit(10).all()

    for p in rows:
        add_result("Approvals", p.product_name, p.status, p.id)

    # Documents
    rows = db.query(DocumentRecord).filter(
        (DocumentRecord.filename.ilike(pattern)) |
        (DocumentRecord.extracted_text.ilike(pattern))
    ).limit(10).all()

    for d in rows:
        add_result("Documents", d.filename, d.uploaded_by, d.id)

    # Audit logs - Admin only
    if user.role == "Admin":
        rows = db.query(AuditLog).filter(
            (AuditLog.actor.ilike(pattern)) |
            (AuditLog.action.ilike(pattern)) |
            (AuditLog.details.ilike(pattern))
        ).limit(10).all()

        for a in rows:
            add_result("Audit & Security", a.action, a.actor, a.id)

    return {"results": results[:50]}

@app.get("/api/health")
def health(): return {"status":"ok","service":"SMART ERP AI"}

@app.post("/api/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email)==form.username.lower()).first()
    if not user or not user.active or not verify_password(form.password,user.password_hash):
        raise HTTPException(401,"Incorrect email or password")
    return {"access_token":make_token(user),"token_type":"bearer"}

@app.get("/api/auth/me")
def me(user: User=Depends(current_user)):
    return {"id":user.id,"email":user.email,"full_name":user.full_name,"role":user.role}

@app.post("/api/users")
def create_user(data: UserCreate, db: Session=Depends(get_db), admin: User=Depends(require_roles("Admin"))):
    if data.role not in ["Admin","Finance","HR","Inventory","Sales","Manager","Viewer"]: raise HTTPException(400,"Invalid role")
    if db.query(User).filter_by(email=data.email.lower()).first(): raise HTTPException(409,"Email already exists")
    user=User(email=data.email.lower(),full_name=data.full_name,role=data.role,password_hash=hash_password(data.password))
    db.add(user); db.commit(); audit(db,admin.email,"user.created",user.email)
    return {"id":user.id,"email":user.email,"role":user.role}

@app.get("/api/dashboard")
def dashboard(db: Session=Depends(get_db), user: User=Depends(current_user)):
    revenue=db.query(func.coalesce(func.sum(Sale.amount),0)).scalar()
    expenses=db.query(func.coalesce(func.sum(FinanceEntry.amount),0)).filter(FinanceEntry.entry_type=="Expense").scalar()
    income=db.query(func.coalesce(func.sum(FinanceEntry.amount),0)).filter(FinanceEntry.entry_type=="Income").scalar()
    products=db.query(Product).count()
    low=db.query(Product).filter(Product.stock<=Product.reorder_level).count()
    employees=db.query(Employee).count()
    sales=db.query(Sale).order_by(Sale.sold_on.desc()).limit(8).all()
    return {"revenue":revenue,"expenses":expenses,"finance_income":income,"estimated_net":income-expenses,"products":products,"low_stock":low,"employees":employees,"sales":[{"product":s.product_name,"quantity":s.quantity,"amount":s.amount,"customer":s.customer,"date":str(s.sold_on)} for s in sales]}

@app.get("/api/products")
def products(db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","Inventory","Manager"))):
    return [{"id":p.id,"sku":p.sku,"name":p.name,"category":p.category,"stock":p.stock,"reorder_level":p.reorder_level,"unit_price":p.unit_price,"low_stock":p.stock<=p.reorder_level} for p in db.query(Product).all()]

@app.post("/api/products")
def add_product(data: ProductCreate, db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","Inventory"))):
    if db.query(Product).filter_by(sku=data.sku).first(): raise HTTPException(409,"SKU already exists")
    p=Product(**data.model_dump()); db.add(p); db.commit(); audit(db,user.email,"product.created",p.sku); return {"id":p.id}

@app.get("/api/sales")
def sales(db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","Finance","Sales","Manager"))):
    return [{"id":s.id,"product":s.product_name,"quantity":s.quantity,"amount":s.amount,"customer":s.customer,"date":str(s.sold_on)} for s in db.query(Sale).order_by(Sale.sold_on.desc()).all()]

@app.post("/api/sales")
def add_sale(data: SaleCreate, db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","Sales","Manager"))):
    s=Sale(**data.model_dump()); db.add(s); db.commit(); audit(db,user.email,"sale.created",s.product_name); return {"id":s.id}

@app.get("/api/employees")
def employees(db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","HR","Manager"))):
    return [{"id":e.id,"code":e.employee_code,"name":e.full_name,"department":e.department,"title":e.job_title} for e in db.query(Employee).all()]

@app.get("/api/finance")
def finance(db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","Finance","Manager"))):
    rows=db.query(FinanceEntry).order_by(FinanceEntry.entry_date.desc()).all()
    return [{"id":x.id,"description":x.description,"type":x.entry_type,"amount":x.amount,"date":str(x.entry_date)} for x in rows]

@app.get("/api/customers")
def customers(db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","Sales","Manager"))):
    return [{"id":c.id,"name":c.name,"email":c.email,"segment":c.segment,"status":c.status} for c in db.query(Customer).all()]

@app.get("/api/suppliers")
def suppliers(db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","Inventory","Manager"))):
    return [{"id":s.id,"name":s.name,"email":s.email,"lead_days":s.lead_days} for s in db.query(Supplier).all()]

@app.get("/api/purchases")
def purchases(db: Session=Depends(get_db), user: User=Depends(current_user)):
    return [{"id":p.id,"product":p.product_name,"quantity":p.quantity,"reason":p.reason,"status":p.status,"requested_by":p.requested_by,"created_at":p.created_at.isoformat()} for p in db.query(PurchaseRequest).order_by(PurchaseRequest.created_at.desc()).all()]

@app.post("/api/purchases")
def create_purchase(data: PurchaseCreate, db: Session=Depends(get_db), user: User=Depends(require_roles("Admin","Inventory","Manager"))):
    p=PurchaseRequest(product_name=data.product_name,quantity=data.quantity,reason=data.reason,requested_by=user.email)
    db.add(p); db.commit(); audit(db,user.email,"purchase.requested",p.product_name); return {"id":p.id,"status":p.status}

@app.post("/api/purchases/{request_id}/decision")
def purchase_decision(request_id:int, decision:str=Form(...), db:Session=Depends(get_db), user:User=Depends(require_roles("Admin","Manager"))):
    if decision not in ["Approved","Rejected"]: raise HTTPException(400,"Decision must be Approved or Rejected")
    p=db.get(PurchaseRequest,request_id)
    if not p: raise HTTPException(404,"Request not found")
    p.status=decision; db.commit(); audit(db,user.email,"purchase."+decision.lower(),str(request_id)); return {"id":p.id,"status":p.status}

@app.get("/api/analytics/forecast")
def forecast(db:Session=Depends(get_db), user:User=Depends(require_roles("Admin","Finance","Sales","Manager"))):
    rows=db.query(Sale).order_by(Sale.sold_on.asc()).all()

    # Sales revenue grouped by product
    product_sales={}
    for s in rows:
        if s.product_name not in product_sales:
            product_sales[s.product_name]={"product":s.product_name,"revenue":0,"quantity":0}
        product_sales[s.product_name]["revenue"]+=s.amount
        product_sales[s.product_name]["quantity"]+=s.quantity

    # Daily revenue trend
    daily_sales={}
    for s in rows:
        day=str(s.sold_on)
        daily_sales[day]=daily_sales.get(day,0)+s.amount

    # Inventory stock levels
    products=db.query(Product).order_by(Product.name.asc()).all()
    inventory_data=[{"product":p.name,"stock":p.stock,"reorder_level":p.reorder_level,"category":p.category} for p in products]

    # Employee distribution by department
    employees=db.query(Employee).all()
    department_counts={}
    for e in employees:
        department_counts[e.department]=department_counts.get(e.department,0)+1

    # Existing transparent 30-day baseline forecast
    forecast_value=None
    method="insufficient_data"
    message="Add more historical sales before forecasting."
    disclaimer="Illustrative baseline, not a validated prediction."

    if len(rows)>=3:
        total=sum(s.amount for s in rows)
        daily=total/max((rows[-1].sold_on-rows[0].sold_on).days+1,1)
        forecast_value=round(daily*30,2)
        method="historical_daily_average_baseline"
        message="Forecast calculated using historical daily average."
        disclaimer="Illustrative baseline, not a validated prediction. Use more historical data and backtesting before business decisions."

    return {
        "method":method,
        "message":message,
        "historical_sales_records":len(rows),
        "forecast_next_30_days":forecast_value,
        "disclaimer":disclaimer,
        "sales_by_product":list(product_sales.values()),
        "revenue_trend":[{"date":k,"revenue":v} for k,v in sorted(daily_sales.items())],
        "inventory_by_product":inventory_data,
        "employees_by_department":[{"department":k,"employees":v} for k,v in sorted(department_counts.items())]
    }
def extract_document_text(filename, raw):
    import json
    import csv
    import io
    from pathlib import Path

    ext = Path(filename).suffix.lower()
    text = ""

    try:
        if ext == ".pdf":
            import fitz
            doc = fitz.open(stream=raw, filetype="pdf")
            text = "\n".join(page.get_text() for page in doc)
            doc.close()

        elif ext in [".txt", ".md", ".csv", ".json", ".xml"]:
            text = raw.decode("utf-8-sig", errors="replace")

        elif ext == ".docx":
            from docx import Document
            doc = Document(io.BytesIO(raw))
            text = "\n".join(p.text for p in doc.paragraphs)
            for table in doc.tables:
                for row in table.rows:
                    text += "\n" + " | ".join(cell.text for cell in row.cells)

        elif ext in [".xlsx", ".xlsm"]:
            from openpyxl import load_workbook
            wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
            for sheet in wb.worksheets:
                text += f"\nSheet: {sheet.title}\n"
                for row in sheet.iter_rows(values_only=True):
                    text += " | ".join(str(v) if v is not None else "" for v in row) + "\n"
            wb.close()

        elif ext == ".xls":
            import xlrd
            wb = xlrd.open_workbook(file_contents=raw)
            for sheet in wb.sheets():
                text += f"\nSheet: {sheet.name}\n"
                for row in range(sheet.nrows):
                    text += " | ".join(str(v) for v in sheet.row_values(row)) + "\n"

        elif ext == ".pptx":
            from pptx import Presentation
            presentation = Presentation(io.BytesIO(raw))
            for slide in presentation.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"

        elif ext == ".rtf":
            from striprtf.striprtf import rtf_to_text
            text = rtf_to_text(raw.decode("utf-8", errors="replace"))

        elif ext == ".odt":
            from odf.opendocument import load
            from odf import text as odf_text
            document = load(io.BytesIO(raw))
            text = "\n".join(str(node) for node in document.getElementsByType(odf_text.P))
            text = " ".join(text.split())

        elif ext == ".ods":
            from odf.opendocument import load
            from odf import table, text as odf_text
            document = load(io.BytesIO(raw))
            for sheet in document.spreadsheet.getElementsByType(table.Table):
                text += f"\nSheet: {sheet.getAttribute('name')}\n"
                for row in sheet.getElementsByType(table.TableRow):
                    values = []
                    for cell in row.getElementsByType(table.TableCell):
                        values.append(" ".join(str(p) for p in cell.getElementsByType(odf_text.P)))
                    text += " | ".join(values) + "\n"

        elif ext == ".odp":
            from odf.opendocument import load
            from odf import draw, text as odf_text
            document = load(io.BytesIO(raw))
            text = "\n".join(str(p) for p in document.getElementsByType(odf_text.P))

        else:
            raise HTTPException(415, f"Unsupported file format: {ext}")

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400, f"Could not extract text from {filename}: {str(exc)[:200]}")

    return text


SUPPORTED_DOCUMENTS = {
    ".pdf", ".docx", ".xlsx", ".xlsm", ".xls", ".pptx",
    ".txt", ".csv", ".json", ".xml", ".md", ".rtf",
    ".odt", ".ods", ".odp"
}


def save_document(filename, extracted_text, user, db):
    record = DocumentRecord(
        filename=Path(filename).name,
        extracted_text=extracted_text[:100000],
        uploaded_by=user.email
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    audit(db, user.email, "document.uploaded", record.filename)
    return {
        "id": record.id,
        "filename": record.filename,
        "characters_extracted": len(extracted_text),
        "preview": extracted_text[:1200]
    }


@app.post("/api/documents")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user)
):
    filename = Path(file.filename or "upload").name
    ext = Path(filename).suffix.lower()

    if ext not in SUPPORTED_DOCUMENTS:
        raise HTTPException(415, "Unsupported document format")

    raw = await file.read(25 * 1024 * 1024 + 1)
    if len(raw) > 25 * 1024 * 1024:
        raise HTTPException(413, "Maximum upload size is 25 MB")

    extracted = extract_document_text(filename, raw)
    return save_document(filename, extracted, user, db)


@app.post("/api/documents/bulk")
async def upload_multiple_documents(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user)
):
    if len(files) > 10:
        raise HTTPException(400, "Maximum 10 files per upload")

    results = []
    for file in files:
        filename = Path(file.filename or "upload").name
        ext = Path(filename).suffix.lower()

        if ext not in SUPPORTED_DOCUMENTS:
            results.append({"filename": filename, "error": "Unsupported format"})
            continue

        raw = await file.read(25 * 1024 * 1024 + 1)
        if len(raw) > 25 * 1024 * 1024:
            results.append({"filename": filename, "error": "File exceeds 25 MB"})
            continue

        try:
            extracted = extract_document_text(filename, raw)
            results.append(save_document(filename, extracted, user, db))
        except HTTPException as exc:
            results.append({"filename": filename, "error": exc.detail})

    return {"uploaded": sum(1 for r in results if "id" in r), "results": results}


@app.post("/api/documents/text")
def save_text_document(
    payload: dict,
    db: Session = Depends(get_db),
    user: User = Depends(current_user)
):
    title = str(payload.get("title", "Text document")).strip()[:255]
    content = str(payload.get("content", "")).strip()

    if not content:
        raise HTTPException(400, "Please enter some text")

    if len(content) > 100000:
        raise HTTPException(413, "Text exceeds 100,000 characters")

    return save_document(title + ".txt", content, user, db)


@app.get("/api/documents")
def documents(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "uploaded_by": d.uploaded_by,
            "created_at": d.created_at.isoformat(),
            "preview": d.extracted_text[:300]
        }
        for d in db.query(DocumentRecord).order_by(DocumentRecord.created_at.desc()).all()
    ]
@app.delete("/api/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("Admin"))
):
    document = db.query(DocumentRecord).filter(
        DocumentRecord.id == document_id
    ).first()

    if not document:
        raise HTTPException(404, "Document not found")

    filename = document.filename

    db.delete(document)
    audit(db, user.full_name, "DELETE_DOCUMENT", filename)
    db.commit()

    return {"message": "Document deleted successfully"}
@app.get("/api/audit")
def audit_logs(db:Session=Depends(get_db), user:User=Depends(require_roles("Admin"))):
    return [{"id":a.id,"actor":a.actor,"action":a.action,"details":a.details,"created_at":a.created_at.isoformat()} for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(200).all()]

@app.post("/api/ai/chat")
def ai_chat(payload: dict, db: Session = Depends(get_db), user: User = Depends(current_user)):
    question = str(payload.get("question", "")).strip()

    if not question or len(question) > 3000:
        raise HTTPException(400, "Enter a question under 3000 characters")

    key = os.getenv("GROQ_API_KEY")

    if not key:
        return {
            "mode": "local",
            "answer": "Groq API is not configured. Please configure GROQ_API_KEY."
        }

    try:
        from openai import OpenAI

        client = OpenAI(
    api_key=key,
    base_url=os.getenv(
        "GROQ_BASE_URL",
        "https://api.groq.com/openai/v1"
    ),
    timeout=120.0,
    max_retries=2
)

        context = {
            "user_role": user.role,
            "available_business_data": {}
        }

        # SALES INFORMATION
        if user.role in ["Admin", "Manager", "Sales", "Finance"]:
            sales = db.query(Sale).all()

            context["available_business_data"]["sales"] = {
                "total_revenue": sum(s.amount for s in sales),
                "total_transactions": len(sales),
                "total_quantity_sold": sum(s.quantity for s in sales),
                "transactions": [
                    {
                        "product": s.product_name,
                        "quantity": s.quantity,
                        "amount": s.amount,
                        "customer": s.customer,
                        "date": s.sold_on.isoformat()
                    }
                    for s in sales
                ]
            }

        # INVENTORY INFORMATION
        if user.role in ["Admin", "Manager", "Inventory"]:
            products = db.query(Product).all()

            context["available_business_data"]["inventory"] = {
                "total_products": len(products),
                "total_stock_units": sum(p.stock for p in products),
                "low_stock_products": [
                    {
                        "name": p.name,
                        "stock": p.stock,
                        "reorder_level": p.reorder_level
                    }
                    for p in products
                    if p.stock <= p.reorder_level
                ],
                "products": [
                    {
                        "name": p.name,
                        "category": p.category,
                        "stock": p.stock,
                        "reorder_level": p.reorder_level,
                        "unit_price": p.unit_price
                    }
                    for p in products
                ]
            }

        # FINANCE INFORMATION
        if user.role in ["Admin", "Manager", "Finance"]:
            entries = db.query(FinanceEntry).all()

            income = sum(
                e.amount for e in entries
                if e.entry_type.lower() == "income"
            )

            expenses = sum(
                e.amount for e in entries
                if e.entry_type.lower() == "expense"
            )

            context["available_business_data"]["finance"] = {
                "total_income": income,
                "total_expenses": expenses,
                "net_balance": income - expenses,
                "transactions": [
                    {
                        "description": e.description,
                        "type": e.entry_type,
                        "amount": e.amount,
                        "date": e.entry_date.isoformat()
                    }
                    for e in entries
                ]
            }

        # HUMAN RESOURCE INFORMATION
        if user.role in ["Admin", "Manager", "HR"]:
            employees = db.query(Employee).all()

            departments = {}

            for employee in employees:
                departments[employee.department] = (
                    departments.get(employee.department, 0) + 1
                )

            context["available_business_data"]["human_resources"] = {
                "total_employees": len(employees),
                "employees_by_department": departments,
                "employees": [
                    {
                        "name": e.full_name,
                        "department": e.department,
                        "job_title": e.job_title
                    }
                    for e in employees
                ]
            }

        response = client.responses.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            input=[
                {
                    "role": "system",
                    "content": (
                        "You are SMART ERP AI, an enterprise business assistant. "
                        "You are a helpful general-purpose AI assistant and enterprise business assistant. Answer general questions using your knowledge, including science, education, programming, history, mathematics, technology and everyday topics. Use supplied ERP business context when questions relate to this organization or its operations. Do not restrict unrelated questions to ERP context. If ERP data is unavailable, mention this only for ERP-specific questions. Never say a general topic is unavailable just because it is outside the business context. "
                        "State when data is insufficient. "
                        "Never invent facts or expose secrets. "
                        "Never recommend executing financial actions without human approval. "
                        "Use concise headings."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        "Business data available to my role: "
                        + str(context)
                        + "\nQuestion: "
                        + question
                    )
                }
            ]
        )

        return {
            "mode": "ai",
            "answer": response.output_text
        }

    except Exception as exc:
        print(
            f"GROQ REQUEST ERROR: {type(exc).__name__}: {exc}",
            flush=True
        )

        return {
            "mode": "error",
            "answer": "Groq AI request failed. Check backend logs."
        }
@app.get("/api/reports/{report_type}")
def generate_business_report(
    report_type: str,
    days: int = 30,
    db: Session = Depends(get_db),
    user: User = Depends(current_user)
):
    if days < 1 or days > 365:
        raise HTTPException(400, "Days must be between 1 and 365")

    permissions = {
        "sales": ["Admin", "Manager", "Sales", "Finance"],
        "finance": ["Admin", "Manager", "Finance"],
        "inventory": ["Admin", "Manager", "Inventory"],
        "hr": ["Admin", "Manager", "HR"],
        "overall": ["Admin", "Manager"]
    }

    if report_type not in permissions:
        raise HTTPException(400, "Invalid report type")

    if user.role not in permissions[report_type]:
        raise HTTPException(403, "You do not have permission to generate this report")

    start_date = date.today() - timedelta(days=days)
    report_data = {}

    if report_type in ["sales", "overall"]:
        sales = db.query(Sale).filter(Sale.sold_on >= start_date).all()
        report_data["sales"] = {
            "total_revenue": sum(s.amount for s in sales),
            "total_transactions": len(sales),
            "total_quantity": sum(s.quantity for s in sales),
            "transactions": [
                {
                    "product": s.product_name,
                    "quantity": s.quantity,
                    "amount": s.amount,
                    "date": s.sold_on.isoformat()
                }
                for s in sales
            ]
        }

    if report_type in ["finance", "overall"]:
        entries = db.query(FinanceEntry).filter(
            FinanceEntry.entry_date >= start_date
        ).all()

        income = sum(e.amount for e in entries if e.entry_type.lower() == "income")
        expenses = sum(e.amount for e in entries if e.entry_type.lower() == "expense")

        report_data["finance"] = {
            "total_income": income,
            "total_expenses": expenses,
            "net_balance": income - expenses,
            "transactions": [
                {
                    "description": e.description,
                    "type": e.entry_type,
                    "amount": e.amount,
                    "date": e.entry_date.isoformat()
                }
                for e in entries
            ]
        }

    if report_type in ["inventory", "overall"]:
        products = db.query(Product).all()

        report_data["inventory"] = {
            "total_products": len(products),
            "total_stock_units": sum(p.stock for p in products),
            "stock_value": sum(p.stock * p.unit_price for p in products),
            "low_stock_count": sum(
                1 for p in products if p.stock <= p.reorder_level
            ),
            "products": [
                {
                    "name": p.name,
                    "sku": p.sku,
                    "category": p.category,
                    "stock": p.stock,
                    "reorder_level": p.reorder_level,
                    "unit_price": p.unit_price
                }
                for p in products
            ]
        }

    if report_type in ["hr", "overall"]:
        employees = db.query(Employee).all()
        departments = {}

        for employee in employees:
            departments[employee.department] = (
                departments.get(employee.department, 0) + 1
            )

        report_data["hr"] = {
            "total_employees": len(employees),
            "employees_by_department": departments,
            "employees": [
                {
                    "name": e.full_name,
                    "department": e.department,
                    "job_title": e.job_title
                }
                for e in employees
            ]
        }

    report_data["report_information"] = {
        "report_type": report_type,
        "generated_by": user.full_name,
        "generated_on": date.today().isoformat(),
        "period_days": days,
        "start_date": start_date.isoformat(),
        "end_date": date.today().isoformat()
    }

    report_text = "ERP data retrieved successfully. AI summary is unavailable."

    key = os.getenv("GROQ_API_KEY")

    if key:
        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=key,
                base_url=os.getenv(
                    "GROQ_BASE_URL",
                    "https://api.groq.com/openai/v1"
                )
            )

            response = client.responses.create(
                model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                input=[
                    {
                        "role": "system",
                        "content": (
                            "You are an ERP business analyst. Generate a "
                            "professional business report using only the "
                            "provided database information. Include an "
                            "executive summary, important findings, "
                            "observations and recommendations. Never invent "
                            "numbers or facts. Clearly identify missing data."
                        )
                    },
                    {
                        "role": "user",
                        "content": str(report_data)
                    }
                ]
            )

            report_text = response.output_text

        except Exception as exc:
            print(f"REPORT AI ERROR: {exc}", flush=True)

    return {
        "success": True,
        "report": report_data,
        "ai_summary": report_text
    }
@app.get("/api/insights")
def insights(db:Session=Depends(get_db), user:User=Depends(current_user)):
    results=[]
    if user.role in ["Admin","Inventory","Manager"]:
        for p in db.query(Product).filter(Product.stock<=Product.reorder_level).all():
            results.append({"type":"warning","title":f"Low stock: {p.name}","detail":f"{p.stock} in stock; reorder level is {p.reorder_level}."})
    if user.role in ["Admin","Finance","Manager"]:
        results.append({"type":"info","title":"Finance overview","detail":"Review the Finance module for current income and expense entries."})
    return results



