from fastapi import HTTPException
from bson import ObjectId
from pymongo import MongoClient, DESCENDING, ASCENDING
from datetime import datetime


async def create(collection, data, name):
    try:
        data = dict(data)
        data["created"] = str(datetime.now())
        data["updated"] = str(datetime.now())
        result = collection.insert_one(data)
        dict_ = dict(collection.find_one({"_id": result.inserted_id}))
        dict_["_id"] = str(dict_["_id"])
        dict_["id"] = str(result.inserted_id)

        dict_["detail"] = str(f"{name} created successfully")
        del dict_["_id"]
        return dict_

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))


from fastapi import HTTPException
from pymongo import DESCENDING


async def get_all(collection, search_dict=None, name="", model=None):
    try:
        filtered_list = []

        documents = collection.find(search_dict or {}).sort("created", DESCENDING)

        for item in documents:
            item = dict(item)
            item["id"] = str(item["_id"])
            del item["_id"]
            try:
                model(**item)
                filtered_list.append(item)
            except Exception:
                continue

        return filtered_list

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))


async def get_all_latest(collection, search_dict=None, name=""):
    try:
        list_ = []
        response_dict = {}
        if search_dict:
            list_ = list(collection.find(search_dict).sort("created_at", DESCENDING))
        else:
            list_ = list(collection.find().sort("created_at", DESCENDING))
            for item in list_:
                item["_id"] = str(item["_id"])
                item["id"] = str(item["_id"])
        response_dict["detail"] = f"{name} retrieved successfully"
        response_dict[name.lower().replace(" ", "_")] = list_
        return list_
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))


async def get_all_with_search_params(collection, search_dict, name):
    try:
        query = {}
        list_ = []
        response_dict = {}
        for field, value in search_dict.items():
            if value:
                # Handle special query operators if necessary (e.g., regex for string matching)
                if isinstance(value, str):
                    query[field] = {
                        "$regex": value,
                        "$options": "i",
                    }  # case-insensitive regex match
                else:
                    query[field] = value
            list_ = list(collection.find(search_dict))
            for item in list_:
                item["_id"] = str(item["_id"])
                item["id"] = str(item["_id"])
        response_dict["detail"] = f"{name} retrieved successfully"
        return list_
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))


async def get_by_id(collection, item_id, name):
    try:
        print(item_id)
        item = collection.find_one({"_id": ObjectId(item_id)})
        if not item:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        dict_ = dict(item)
        dict_["id"] = f"{item_id}"
        dict_["_id"] = str(dict_["_id"])
        del dict_["_id"]
        return dict_
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))


async def update(collection, item_id, updates, name):
    try:
        if not updates:
            raise HTTPException(
                status_code=400, detail=f"No {name} data provided for update"
            )
        updates["updated"] = str(datetime.now())
        result = collection.update_one({"_id": ObjectId(item_id)}, {"$set": updates})
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        dict_ = dict(collection.find_one({"_id": ObjectId(item_id)}))
        dict_["detail"] = f"{name} updated successfully"
        dict_["id"] = str(item_id)
        dict_["_id"] = str(dict_["_id"])
        return dict_
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))


async def delete(collection, item_id, name):
    try:
        result = collection.delete_one({"_id": ObjectId(item_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        dict_ = {}
        dict_["detail"] = f"{name} deleted successfully"
        return dict_

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        raise HTTPException(status_code=403, detail=str(e))
