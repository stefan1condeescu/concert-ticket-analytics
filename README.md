# Concert Ticket Analytics

A Streamlit app for managing concert ticket orders and exploring sales in MongoDB. Each order references a concert and stores its Standard and VIP ticket lines together in one document. The order screen uses PyMongo to create, view, update and delete orders.

Four aggregation pipelines analyze paid orders. The charts show monthly revenue in RON, ticket sales by category, concerts above 80% occupancy and the distribution of order values. Each report includes the results table and the pipeline behind it.

## Reports

The reports below use the eight orders in [the project dataset](concert_tickets.mongodb.js). Seven orders are paid.

![Monthly ticket revenue by month, in RON](docs/monthly-revenue.png)
![Share of venue capacity sold for concerts above 80% occupancy](docs/concert-occupancy.png)

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

**Database setup.** In NoSQLBooster, run the collection definitions and inserts in [the MongoDB worksheet](concert_tickets.mongodb.js) once on a fresh `concert_tickets` database (through the eight-order count). Enter the connection string in the app, then select **Reports**. For a local MongoDB instance on its default port, use `mongodb://127.0.0.1:27017`.
