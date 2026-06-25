from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from models import Product as PydanticProduct  # Name conflict se bachne ke liye rename kiya
from database import session, engine
import database_models
from sqlalchemy.orm import Session

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], # Sabhi origins ko allow kar diya ha, production mein specific karna chahiye
    allow_methods=["*"],
    allow_headers=["*"],
)


# Database tables create karne ke liye
database_models.Base.metadata.create_all(bind=engine)

@app.get("/")
def greet():
    return "Hello, World!"

# Yeh initial data sirf pehli baar DB mein daalne ke liye ha
initial_products = [
    {"id": 1, "name": "Product 1", "description": "Description for Product 1", "price": 10.99, "quantity": 100},
    {"id": 2, "name": "Product 2", "description": "Description for Product 2", "price": 19.99, "quantity": 50},
    {"id": 3, "name": "Product 3", "description": "Description for Product 3", "price": 5.99, "quantity": 200}
]

def init_db():
    db = session()
    # Safe check: Agar database pehle se khali ha, sirf tabhi data seed karo
    if db.query(database_models.Product).count() == 0:
        for prod in initial_products:
            # model_dump() hata diya, direct unpack (**) kiya ha
            db.add(database_models.Product(**prod))
        db.commit()
        print("Initial products seeded into PostgreSQL successfully!")
    db.close()

# Server start hote hi check karega aur data seed karega
init_db()


# 1. GET ALL PRODUCTS (From PostgreSQL)
@app.get("/products")
def get_all_products():
    db = session()
    # Database se saare products utha ke laao
    db_products = db.query(database_models.Product).all()
    db.close()
    return db_products


# 2. GET PRODUCT BY ID (From PostgreSQL)
@app.get("/product/{product_id}")
def get_product_by_id(product_id: int):
    db = session()
    product = db.query(database_models.Product).filter(database_models.Product.id == product_id).first()
    db.close()
    
    if product:
        return product
    return {"error": "Product not found"}


# 3. POST / ADD PRODUCT (Into PostgreSQL)
@app.post("/products")
def add_product(product: PydanticProduct):    
    db = session()
    # Frontend se aaya data model_dump() kar ke DB model mein badla
    new_db_product = database_models.Product(**product.model_dump())
    
    db.add(new_db_product)
    db.commit()
    db.refresh(new_db_product)  # Nayi ID database se fetch karne ke liye
    db.close()
    return new_db_product


# 4. PUT / UPDATE PRODUCT (In PostgreSQL)
@app.put("/products/{id}")
def update_product(id: int, updated_product: PydanticProduct):
    db = session()
    db_product = db.query(database_models.Product).filter(database_models.Product.id == id).first()
    
    if db_product:
        # Loop chala kar saari fields update kar do
        for key, value in updated_product.model_dump(exclude={"id"}).items():
            setattr(db_product, key, value)
            
        db.commit()
        db.refresh(db_product)
        db.close()
        return db_product
        
    db.close()
    return {"error": "Product not found"}


# 5. DELETE PRODUCT (From PostgreSQL)
@app.delete("/products/{id}")
def delete_product(id: int):
    db = session()
    db_product = db.query(database_models.Product).filter(database_models.Product.id == id).first()
    
    if db_product:
        db.delete(db_product)
        db.commit()
        db.close()
        return {"message": "Product deleted successfully from DB"}
        
    db.close()
    return {"error": "Product not found"}