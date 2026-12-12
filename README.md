# tor-scrapy
Docker Compose demo using Scrapy and OpenSearch. The demo pins OpenSearch and OpenSearch Dashboards to published images from the same minor release line (OpenSearch 3.10.1 and Dashboards 3.10.0). The bundled search stack disables authentication and is intended for a trusted test network only. Do not expose it to the internet.

## What you need
- docker
- docker-compose
- internet connection :\

## How to create and run
You can set the entrypoint for the crawler in the docker-compose.yml under scrapy / urls. Many urls are comma separated.
```
docker-compose up -d
```
The crawler starts its work automatically.

## How to stop / start
```
docker-compose stop
docker-compose start
```

## How to delete
```
docker-compose down
```

## Use
To find something in your index, open OpenSearch Dashboards.
Open the address in your browser:
```
http://localhost:5601
```
As index pattern set __"crawler"__. Timefield name is __"timestamp"__.

Then click on "discover" on the left side to see all found pages.
To search for an entry, type the keywords into the Dashboards search bar on the top.
See the [OpenSearch Dashboards documentation](https://docs.opensearch.org/latest/dashboards/).

## Upgrade and verification

Use a new Compose project and a fresh data volume for this demo when moving from the old OpenSearch 2.4.1 images to 3.x. Do not point a 3.x container at the old data volume. Keep any existing data separately if you need it.

CI checks the page parser with synthetic HTML and verifies index writes and reads against a disposable OpenSearch instance. The smoke test starts OpenSearch and Dashboards only. It never starts Tor or the crawler.

