from pymongo import MongoClient

mongo_client = None
db = None
mongo = None  # alias, since some route files import "mongo" directly

def init_mongo(app):
    global mongo_client, db, mongo
    mongo_client = MongoClient(app.config["MONGO_URI"])
    db = mongo_client.get_default_database()
    mongo = db  # keep both names pointing to the same db object
    return db