import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from bson import ObjectId

from database import db, create_document, get_documents
from schemas import Product as ProductSchema


class ProductOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    price: float
    category: str
    in_stock: bool = True
    images: List[str] = []
    sizes: List[str] = []
    colors: List[str] = []
    tags: List[str] = []
    featured: bool = False
    new_arrival: bool = False

    class Config:
        from_attributes = True


def serialize_doc(doc) -> dict:
    if not doc:
        return {}
    d = dict(doc)
    if d.get("_id"):
        d["id"] = str(d.pop("_id"))
    return d


app = FastAPI(title="Streetwear Fashion API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "Streetwear API running"}


@app.get("/test")
def test_database():
    response = {
        "backend": "✅ Running",
        "database": "❌ Not Available",
        "database_url": "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set",
        "database_name": "✅ Set" if os.getenv("DATABASE_NAME") else "❌ Not Set",
        "connection_status": "Not Connected",
        "collections": [],
    }

    try:
        if db is not None:
            response["database"] = "✅ Connected"
            response["connection_status"] = "Connected"
            try:
                response["collections"] = db.list_collection_names()
                response["database"] = "✅ Connected & Working"
            except Exception as e:
                response["database"] = f"⚠️ Connected but error: {str(e)[:60]}"
        else:
            response["database"] = "⚠️ Available but not initialized"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:60]}"
    return response


# ---------- Seed data utilities ----------
SEED_PRODUCTS: List[dict] = [
    {
        "title": "Monolith Heavyweight Hoodie",
        "description": "Oversized premium fleece with tonal embroidery.",
        "price": 120.0,
        "category": "Hoodies",
        "in_stock": True,
        "images": [
            "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?q=80&w=1600&auto=format&fit=crop",
            "https://images.unsplash.com/photo-1516826957135-700dedea698c?q=80&w=1600&auto=format&fit=crop",
        ],
        "sizes": ["S", "M", "L", "XL"],
        "colors": ["Onyx", "Bone"],
        "tags": ["street", "oversized", "winter"],
        "featured": True,
        "new_arrival": True,
    },
    {
        "title": "Circuit Nylon Cargo Pant",
        "description": "Technical ripstop with articulated knees and magnetic closures.",
        "price": 140.0,
        "category": "Pants",
        "in_stock": True,
        "images": [
            "https://images.unsplash.com/photo-1503341455253-b2e723bb3dbb?q=80&w=1600&auto=format&fit=crop",
        ],
        "sizes": ["28", "30", "32", "34"],
        "colors": ["Shadow", "Olive"],
        "tags": ["techwear", "utility"],
        "featured": True,
        "new_arrival": False,
    },
    {
        "title": "Apex Leather Sneaker",
        "description": "Italian leather low-top with Vibram outsole.",
        "price": 260.0,
        "category": "Footwear",
        "in_stock": True,
        "images": [
            "https://images.unsplash.com/photo-1542291026-7eec264c27ff?q=80&w=1600&auto=format&fit=crop",
        ],
        "sizes": ["7", "8", "9", "10", "11"],
        "colors": ["White", "Black"],
        "tags": ["sneaker", "leather", "luxury"],
        "featured": False,
        "new_arrival": True,
    },
    {
        "title": "Halo Boxy Tee",
        "description": "Mercerized cotton jersey with dropped shoulders.",
        "price": 65.0,
        "category": "T-Shirts",
        "in_stock": True,
        "images": [
            "https://images.unsplash.com/photo-1618354691438-c1d6fdd9a1ed?q=80&w=1600&auto=format&fit=crop",
        ],
        "sizes": ["S", "M", "L", "XL"],
        "colors": ["Ivory", "Jet"],
        "tags": ["essentials"],
        "featured": False,
        "new_arrival": False,
    },
]


def ensure_seed():
    if db is None:
        return
    count = db["product"].count_documents({})
    if count == 0:
        for p in SEED_PRODUCTS:
            try:
                create_document("product", p)
            except Exception:
                pass


@app.on_event("startup")
def on_startup():
    try:
        ensure_seed()
    except Exception:
        # Ignore seeding errors in startup to not block the app
        pass


# ---------- API Endpoints ----------
@app.get("/api/products", response_model=List[ProductOut])
def list_products(
    category: Optional[str] = None,
    featured: Optional[bool] = None,
    search: Optional[str] = None,
    limit: int = Query(24, ge=1, le=100),
):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not configured")

    query: dict = {}
    if category:
        query["category"] = {"$regex": f"^{category}$", "$options": "i"}
    if featured is not None:
        query["featured"] = featured
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$regex": search, "$options": "i"}},
        ]

    docs = db["product"].find(query).limit(limit)
    products = [serialize_doc(d) for d in docs]
    return products


@app.get("/api/products/{product_id}", response_model=ProductOut)
def get_product(product_id: str):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not configured")
    try:
        doc = db["product"].find_one({"_id": ObjectId(product_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid product id")

    if not doc:
        raise HTTPException(status_code=404, detail="Product not found")

    return serialize_doc(doc)


class CreateProduct(BaseModel):
    title: str
    description: Optional[str] = None
    price: float
    category: str
    in_stock: bool = True
    images: List[str] = []
    sizes: List[str] = []
    colors: List[str] = []
    tags: List[str] = []
    featured: bool = False
    new_arrival: bool = False


@app.post("/api/products", response_model=dict)
def create_product(payload: CreateProduct):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not configured")
    try:
        product = ProductSchema(
            title=payload.title,
            description=payload.description,
            price=payload.price,
            category=payload.category,
            in_stock=payload.in_stock,
            images=payload.images,
            sizes=payload.sizes,
            colors=payload.colors,
            tags=payload.tags,
            featured=payload.featured,
            new_arrival=payload.new_arrival,
        )
        inserted_id = create_document("product", product)
        return {"id": inserted_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/collections", response_model=List[str])
def get_collections():
    if db is None:
        return []
    cats = db["product"].distinct("category")
    return cats


@app.get("/api/featured", response_model=List[ProductOut])
def get_featured(limit: int = Query(8, ge=1, le=24)):
    if db is None:
        return []
    docs = db["product"].find({"featured": True}).limit(limit)
    return [serialize_doc(d) for d in docs]


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
