# Database to store the user data and material / construction prices.

# Docker létrehozása
~~~bash
cd database
~~~
**Docker indítása:**  
~~~bash
docker compose up
~~~
**Docker újraindításnál érdemes meghívni a down-t:**  
~~~bash
docker compose down -v
~~~
## DB docker futtatása
~~~bash
docker exec -it tndr22_postgres psql -U tndr22_user -d tndr22_db
~~~
