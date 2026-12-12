FROM python:3.13-slim

WORKDIR /crawler
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY TorCrawler.py .

CMD ["scrapy", "runspider", "TorCrawler.py"]
