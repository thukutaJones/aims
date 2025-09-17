
from pymongo import MongoClient
from configs.env_variables import MONGO_DB,DB_NAME
from fastapi import HTTPException
class DB:
    def __init__(self):
        self.db=None
        try:
            client= MongoClient(MONGO_DB)
            self.db = client[DB_NAME]
            print('MongoDB connected...')
        except HTTPException as e:
            raise e
        except Exception as e :
            raise HTTPException(status_code=400, detail='MongoDB failed to start')
db=DB().db
def get_collection(collection_name):
    try:
        collection=db[collection_name]
        return collection
    except HTTPException as e:
        raise e
    except Exception as e :
        raise HTTPException(status_code=400, detail=f'Collection `{collection_name}` operation failed')

