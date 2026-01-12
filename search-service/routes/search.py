from flask import Blueprint, request, jsonify, current_app
import sys
sys.path.insert(0, '/app/shared')
from shared.decorators import roles_required, login_required

from shared.extensions import db
from indexer import StudioIndexer

search_bp = Blueprint('search', __name__)


def get_indexer():
    """Get StudioIndexer instance"""
    return StudioIndexer(current_app.config['ELASTICSEARCH_URL'])


@search_bp.route('/studios', methods=['GET'])
def search_studios():
    """
    Search studios with various filters
    
    Query params:
        - q: text search query
        - city: filter by city
        - min_price: minimum price per hour
        - max_price: maximum price per hour
        - equipment_type: filter by equipment type
        - is_active: filter active studios (true/false)
        - size: number of results (default 10)
        - page: page number (default 1)
    """
    try:
        indexer = get_indexer()
        
        # Parse query parameters
        query_params = {
            'q': request.args.get('q'),
            'city': request.args.get('city'),
            'min_price': request.args.get('min_price'),
            'max_price': request.args.get('max_price'),
            'equipment_type': request.args.get('equipment_type'),
            'size': int(request.args.get('size', 10)),
            'from_': (int(request.args.get('page', 1)) - 1) * int(request.args.get('size', 10))
        }
        
        # Parse is_active
        if request.args.get('is_active'):
            query_params['is_active'] = request.args.get('is_active').lower() == 'true'
        
        # Execute search
        results = indexer.search_studios(query_params)
        
        return jsonify({
            'success': True,
            'query': {k: v for k, v in query_params.items() if v is not None},
            'total': results['total'],
            'page': int(request.args.get('page', 1)),
            'size': query_params['size'],
            'took_ms': results['took_ms'],
            'results': results['results']
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Search failed',
            'details': str(e)
        }), 500


@search_bp.route('/studios/aggregations', methods=['GET'])
def get_aggregations():
    """Get aggregations for faceted search"""
    try:
        indexer = get_indexer()
        aggs = indexer.get_aggregations()
        
        return jsonify({
            'success': True,
            'aggregations': {
                'cities': [
                    {'city': bucket['key'], 'count': bucket['doc_count']}
                    for bucket in aggs['cities']['buckets']
                ],
                'equipment_types': [
                    {'type': bucket['key'], 'count': bucket['doc_count']}
                    for bucket in aggs['equipment_types']['buckets']
                ],
                'price_ranges': [
                    {'price': bucket['key'], 'count': bucket['doc_count']}
                    for bucket in aggs['price_ranges']['buckets']
                ],
                'avg_price': aggs['avg_price']['value'],
                'active_studios': aggs['active_count']['doc_count']
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Failed to get aggregations',
            'details': str(e)
        }), 500


@search_bp.route('/studios/suggestions', methods=['GET'])
def get_suggestions():
    """
    Get autocomplete suggestions
    
    Query params:
        - q: partial query
    """
    query = request.args.get('q', '')
    
    if not query or len(query) < 2:
        return jsonify({
            'success': False,
            'error': 'Query too short (min 2 characters)'
        }), 400
    
    try:
        indexer = get_indexer()
        
        body = {
            "query": {
                "multi_match": {
                    "query": query,
                    "fields": ["name^3", "city^2", "description"],
                    "type": "bool_prefix"
                }
            },
            "size": 5,
            "_source": ["name", "city", "id"]
        }
        
        response = indexer.es.search(index=indexer.index_name, body=body)
        
        suggestions = [
            {
                'id': hit['_source']['id'],
                'name': hit['_source']['name'],
                'city': hit['_source']['city']
            }
            for hit in response['hits']['hits']
        ]
        
        return jsonify({
            'success': True,
            'query': query,
            'suggestions': suggestions
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Failed to get suggestions',
            'details': str(e)
        }), 500


@search_bp.route('/index/create', methods=['POST'])
def create_index():
    """Create ElasticSearch index (admin only)"""
    try:
        indexer = get_indexer()
        indexer.create_index()
        
        return jsonify({
            'success': True,
            'message': f"Index '{indexer.index_name}' created"
        }), 201
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Failed to create index',
            'details': str(e)
        }), 500


@search_bp.route('/index/delete', methods=['DELETE'])
@roles_required('admin')
def delete_index():
    """Delete ElasticSearch index (admin only)"""
    try:
        indexer = get_indexer()
        indexer.delete_index()
        
        return jsonify({
            'success': True,
            'message': f"Index '{indexer.index_name}' deleted"
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Failed to delete index',
            'details': str(e)
        }), 500


@search_bp.route('/index/bulk', methods=['POST'])
def bulk_index():
    """Bulk index all studios from database"""
    try:
        indexer = get_indexer()
        
        from flask import current_app
        with current_app.app_context():
            success, failed = indexer.bulk_index_all_studios()
        
        return jsonify({
            'success': True,
            'message': f'Indexed {success} studios',
            'indexed': success,
            'failed': failed
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Bulk indexing failed',
            'details': str(e)
        }), 500


@search_bp.route('/index/studio/<int:studio_id>', methods=['POST'])
def index_studio(studio_id):
    """Index or update a single studio"""
    try:
        indexer = get_indexer()
        
        from flask import current_app
        with current_app.app_context():
            doc = indexer.update_studio(studio_id)
        
        if doc:
            return jsonify({
                'success': True,
                'message': f'Studio {studio_id} indexed',
                'document': doc
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': f'Studio {studio_id} not found'
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Indexing failed',
            'details': str(e)
        }), 500


@search_bp.route('/index/studio/<int:studio_id>', methods=['DELETE'])
def delete_studio_from_index(studio_id):
    """Delete studio from index"""
    try:
        indexer = get_indexer()
        deleted = indexer.delete_studio(studio_id)
        
        if deleted:
            return jsonify({
                'success': True,
                'message': f'Studio {studio_id} removed from index'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': f'Studio {studio_id} not found in index'
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Deletion failed',
            'details': str(e)
        }), 500