import pymongo
import sys

uri = "mongodb+srv://tolgaolgun47:mongo%40db123@cluster0.yun3ufp.mongodb.net/Mizo-BDT?retryWrites=true&w=majority"

try:
    client = pymongo.MongoClient(uri)
    # The ping command is cheap and does not require auth.
    client.admin.command('ping')
    print("Pinged your deployment. You successfully connected to MongoDB!")
    
    db = client['Mizo-BDT']
    print(f"Connected to database: {db.name}")
    
    # Try to list collections
    collections = db.list_collection_names()
    print(f"Collections: {collections}")

except Exception as e:
    print(f"An error occurred: {e}")
    sys.exit(1)
