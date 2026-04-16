# Database to store the user data and material / construction prices.

# Docker létrehozása
cd database
docker compose up
docker compose down -v

## DB docker futtatása
docker exec -it tndr22_postgres psql -U tndr22_user -d tndr22_db

