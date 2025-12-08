import traceback
from django.http import JsonResponse

class ErrorLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        error_details = traceback.format_exc()
        print(f"ERROR: {error_details}")
        return None  # Let Django handle it normally