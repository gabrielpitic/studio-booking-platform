from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk
import sys
sys.path.insert(0, '/app/shared')

from shared.models import Studio, Equipment
from shared.extensions import db
from datetime import datetime


class StudioIndexer:
    def __init__(self, es_url):
        self.es = Elasticsearch([es_url])
        self.index_name = 'studios'
    
    def create_index(self):
        """Create ElasticSearch index with mappings"""
        if self.es.indices.exists(index=self.index_name):
            print(f"Index '{self.index_name}' already exists")
            return
        
        mappings = {
            "mappings": {
                "properties": {
                    "id": {"type": "integer"},
                    "name": {
                        "type": "text",
                        "fields": {
                            "keyword": {"type": "keyword"}
                        }
                    },
                    "description": {"type": "text"},
                    "address": {"type": "text"},
                    "city": {
                        "type": "text",
                        "fields": {
                            "keyword": {"type": "keyword"}
                        }
                    },
                    "price_per_hour": {"type": "float"},
                    "is_active": {"type": "boolean"},
                    "owner_id": {"type": "integer"},
                    "owner_username": {"type": "keyword"},
                    "equipment_count": {"type": "integer"},
                    "equipment_types": {"type": "keyword"},
                    "created_at": {"type": "date"},
                    "indexed_at": {"type": "date"}
                }
            }
        }
        
        self.es.indices.create(index=self.index_name, body=mappings)
        print(f"Created index '{self.index_name}'")
    
    def delete_index(self):
        """Delete the index"""
        if self.es.indices.exists(index=self.index_name):
            self.es.indices.delete(index=self.index_name)
            print(f"Deleted index '{self.index_name}'")
    
    def index_studio(self, studio):
        """Index a single studio"""
        # Get equipment for this studio
        equipment = Equipment.query.filter_by(studio_id=studio.id).all()
        equipment_types = list(set([eq.type for eq in equipment]))
        
        doc = {
            "id": studio.id,
            "name": studio.name,
            "description": studio.description or "",
            "address": studio.address,
            "city": studio.city,
            "price_per_hour": float(studio.price_per_hour),
            "is_active": studio.is_active,
            "owner_id": studio.owner_id,
            "owner_username": studio.owner.username,
            "equipment_count": len(equipment),
            "equipment_types": equipment_types,
            "created_at": studio.created_at.isoformat(),
            "indexed_at": datetime.utcnow().isoformat()
        }
        
        self.es.index(index=self.index_name, id=studio.id, body=doc)
        return doc
    
    def bulk_index_all_studios(self):
        """Index all studios from database"""
        studios = Studio.query.all()
        
        actions = []
        for studio in studios:
            equipment = Equipment.query.filter_by(studio_id=studio.id).all()
            equipment_types = list(set([eq.type for eq in equipment]))
            
            doc = {
                "_index": self.index_name,
                "_id": studio.id,
                "_source": {
                    "id": studio.id,
                    "name": studio.name,
                    "description": studio.description or "",
                    "address": studio.address,
                    "city": studio.city,
                    "price_per_hour": float(studio.price_per_hour),
                    "is_active": studio.is_active,
                    "owner_id": studio.owner_id,
                    "owner_username": studio.owner.username,
                    "equipment_count": len(equipment),
                    "equipment_types": equipment_types,
                    "created_at": studio.created_at.isoformat(),
                    "indexed_at": datetime.utcnow().isoformat()
                }
            }
            actions.append(doc)
        
        if actions:
            success, failed = bulk(self.es, actions)
            print(f"Bulk indexed {success} studios, {failed} failed")
            return success, failed
        
        return 0, 0
    
    def update_studio(self, studio_id):
        """Update a single studio in index"""
        studio = Studio.query.get(studio_id)
        if not studio:
            return None
        
        return self.index_studio(studio)
    
    def delete_studio(self, studio_id):
        """Delete studio from index"""
        if self.es.exists(index=self.index_name, id=studio_id):
            self.es.delete(index=self.index_name, id=studio_id)
            return True
        return False
    
    def search_studios(self, query_params):
        """
        Search studios with filters
        
        query_params:
            - q: text search query
            - city: filter by city
            - min_price: minimum price per hour
            - max_price: maximum price per hour
            - equipment_type: filter by equipment type
            - is_active: filter active studios
            - size: number of results (default 10)
            - from_: pagination offset
        """
        must_conditions = []
        filter_conditions = []
        
        # Text search on name and description
        if query_params.get('q'):
            must_conditions.append({
                "multi_match": {
                    "query": query_params['q'],
                    "fields": ["name^3", "description", "address"],
                    "type": "best_fields",
                    "fuzziness": "AUTO"
                }
            })
        
        # City filter
        if query_params.get('city'):
            filter_conditions.append({
                "term": {"city.keyword": query_params['city']}
            })
        
        # Price range filter
        price_range = {}
        if query_params.get('min_price'):
            price_range['gte'] = float(query_params['min_price'])
        if query_params.get('max_price'):
            price_range['lte'] = float(query_params['max_price'])
        
        if price_range:
            filter_conditions.append({
                "range": {"price_per_hour": price_range}
            })
        
        # Equipment type filter
        if query_params.get('equipment_type'):
            filter_conditions.append({
                "term": {"equipment_types": query_params['equipment_type']}
            })
        
        # Active filter
        if query_params.get('is_active') is not None:
            filter_conditions.append({
                "term": {"is_active": query_params['is_active']}
            })
        
        # Build query
        if not must_conditions:
            # No text search, just match all with filters
            query = {"match_all": {}}
        else:
            query = {
                "bool": {
                    "must": must_conditions
                }
            }
        
        # Add filters
        if filter_conditions:
            if "bool" not in query:
                query = {"bool": {"must": query}}
            query["bool"]["filter"] = filter_conditions
        
        # Execute search
        body = {
            "query": query,
            "size": query_params.get('size', 10),
            "from": query_params.get('from_', 0),
            "sort": [
                {"_score": {"order": "desc"}},
                {"created_at": {"order": "desc"}}
            ]
        }
        
        response = self.es.search(index=self.index_name, body=body)
        
        return {
            "total": response['hits']['total']['value'],
            "results": [hit['_source'] for hit in response['hits']['hits']],
            "took_ms": response['took']
        }
    
    def get_aggregations(self):
        """Get aggregations for faceted search"""
        body = {
            "size": 0,
            "aggs": {
                "cities": {
                    "terms": {"field": "city.keyword", "size": 20}
                },
                "equipment_types": {
                    "terms": {"field": "equipment_types", "size": 50}
                },
                "price_ranges": {
                    "histogram": {
                        "field": "price_per_hour",
                        "interval": 50
                    }
                },
                "avg_price": {
                    "avg": {"field": "price_per_hour"}
                },
                "active_count": {
                    "filter": {"term": {"is_active": True}}
                }
            }
        }
        
        response = self.es.search(index=self.index_name, body=body)
        return response['aggregations']
    