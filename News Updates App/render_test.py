import os
import django
from types import SimpleNamespace

os.environ.setdefault('DJANGO_SETTINGS_MODULE','newsapp.settings')
django.setup()
from django.template.loader import render_to_string

page_obj = SimpleNamespace(number=1, paginator=SimpleNamespace(page_range=[1], num_pages=1), has_previous=lambda: False, has_next=lambda: False)

sample = {
    'news': [
        {
            'banner': "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='800' height='160'><rect width='100%' height='100%' fill='%23e9eef3'/><text x='50%' y='50%' dominant-baseline='middle' text-anchor='middle' fill='%23555' font-size='20'>Banner</text></svg>",
            'title': 'Where is Jack Ma, China\'s e-commerce pioneer? - India Today',
            'description': 'Alibaba founder Jack Ma\'s absence from public view in the past two months, including missing the final',
            'source': {'name': 'India Today'},
            'url': '#'
        },
        {
            'banner': "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='800' height='160'><rect width='100%' height='100%' fill='%2366b2ff'/></svg>",
            'title': 'Pledging to stay in White House, Trump urges Pence to come through to steal second term - Times of India',
            'description': 'US News: Pledging that he would "fight like hell" to remain in the White House',
            'source': {'name': 'Times of India'},
            'url': '#'
        }
    ],
    'categories': ['World', 'Nation', 'Business', 'Technology', 'Entertainment', 'Sports', 'Science', 'Health'],
    'category': 'Business',
    'page_obj': page_obj
}

html = render_to_string('index.html', sample)
print(html[:2000])
print('\n---TRUNCATED---\n')
