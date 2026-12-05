// Concert ticket sales in MongoDB
// NoSQLBooster worksheet. Run the blocks in order on a fresh concert_tickets database.
// Run the setup and inserts once. Select an individual report to run it again.

// Select the project database and check its name
use concert_tickets
db.getName()

// Create the concerts collection with schema validation
db.createCollection("concerts", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["_id", "name", "venue", "concertDate", "capacity"],
    properties: {
      _id: { bsonType: "string" },
      name: { bsonType: "string", minLength: 1 },
      venue: { bsonType: "string", minLength: 1 },
      concertDate: { bsonType: "date" },
      capacity: {
        bsonType: ["int", "double"], minimum: 1, multipleOf: 1
      }
    }
  } }
})

// Create the orders collection with schema validation
db.createCollection("orders", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["_id", "concertId", "orderDate", "status", "tickets"],
    properties: {
      _id: { bsonType: "string" }, concertId: { bsonType: "string" },
      orderDate: { bsonType: "date" },
      status: { enum: ["paid", "cancelled"] },
      tickets: { bsonType: "array", minItems: 1, items: {
        bsonType: "object",
        required: ["category", "quantity", "unitPrice"],
        properties: {
          category: { enum: ["Standard", "VIP"] },
          quantity: {
            bsonType: ["int", "double"], minimum: 1, multipleOf: 1
          },
          unitPrice: { bsonType: ["int", "double"], minimum: 0 }
        }
      } }
    }
  } }
})

// Insert three sample concerts
db.concerts.insertMany([
  { _id: "C1", name: "Attic Jazz", venue: "The Attic",
    concertDate: ISODate("2026-11-20"), capacity: 20 },
  { _id: "C2", name: "Acoustic Evening", venue: "The Workshop",
    concertDate: ISODate("2026-11-21"), capacity: 10 },
  { _id: "C3", name: "Club Rock Night", venue: "North Club",
    concertDate: ISODate("2026-11-22"), capacity: 40 }
])

// List concerts and venue capacities
db.concerts.find(
  {}, { name: 1, capacity: 1 }
).sort({ _id: 1 })

// Insert the first four orders
db.orders.insertMany([
  { _id: "P01", concertId: "C1", status: "paid",
    orderDate: ISODate("2026-10-10"), tickets: [
      { category: "Standard", quantity: 1, unitPrice: 60 }
    ] },
  { _id: "P02", concertId: "C1", status: "paid",
    orderDate: ISODate("2026-10-18"), tickets: [
      { category: "Standard", quantity: 2, unitPrice: 60 },
      { category: "VIP", quantity: 1, unitPrice: 110 }
    ] },
  { _id: "P03", concertId: "C1", status: "paid",
    orderDate: ISODate("2026-11-01"), tickets: [
      { category: "Standard", quantity: 5, unitPrice: 60 },
      { category: "VIP", quantity: 2, unitPrice: 110 }
    ] },
  { _id: "P04", concertId: "C1", status: "paid",
    orderDate: ISODate("2026-11-04"), tickets: [
      { category: "Standard", quantity: 6, unitPrice: 60 }
    ] }
])

// Insert the remaining four orders, including a cancelled order
db.orders.insertMany([
  { _id: "P05", concertId: "C2", status: "paid",
    orderDate: ISODate("2026-10-23"), tickets: [
      { category: "Standard", quantity: 5, unitPrice: 40 }
    ] },
  { _id: "P06", concertId: "C2", status: "paid",
    orderDate: ISODate("2026-11-06"), tickets: [
      { category: "Standard", quantity: 3, unitPrice: 40 }
    ] },
  { _id: "P07", concertId: "C2", status: "cancelled",
    orderDate: ISODate("2026-11-07"), tickets: [
      { category: "VIP", quantity: 2, unitPrice: 80 }
    ] },
  { _id: "P08", concertId: "C3", status: "paid",
    orderDate: ISODate("2026-11-08"), tickets: [
      { category: "VIP", quantity: 2, unitPrice: 95 }
    ] }
])

// Count all eight orders
db.orders.countDocuments({})

// Create a test order
db.orders.insertOne({
  _id: "TEST01", concertId: "C3", orderDate: ISODate("2026-11-10"),
  status: "paid",
  tickets: [{ category: "Standard", quantity: 2, unitPrice: 50 }]
})

// Read the test order
db.orders.findOne({ _id: "TEST01" })

// Validation example: MongoDB rejects a quantity of zero (error 121)
// To see the validation error, select only the insertOne call inside this comment and run it.
/*
db.orders.insertOne({
  _id: "TEST_INVALID", concertId: "C3", orderDate: ISODate("2026-11-10"),
  status: "paid",
  tickets: [{ category: "Standard", quantity: 0, unitPrice: 50 }]
})
*/

// Change the first ticket quantity from two to three
db.orders.updateOne(
  { _id: "TEST01" },
  { $set: { "tickets.0.quantity": 3 } }
)

// Read the updated order
db.orders.findOne({ _id: "TEST01" })

// Delete the test order
db.orders.deleteOne({ _id: "TEST01" })

// Verify that the test order is gone
db.orders.countDocuments({ _id: "TEST01" })

// Monthly revenue in RON for paid orders
db.orders.aggregate()
    .match({ status: "paid" })
    .unwind("$tickets")
    .group({
        _id: { $dateToString: { format: "%Y-%m", date: "$orderDate" } },
        revenue: { $sum: { $multiply: ["$tickets.quantity", "$tickets.unitPrice"] } }
    })
    .sort({ _id: 1 })
    .project({ _id: 0, month: "$_id", revenue: 1 })

// Tickets sold and revenue in RON by category
db.orders.aggregate()
    .match({ status: "paid" })
    .unwind("$tickets")
    .group({
        _id: "$tickets.category",
        ticketsSold: { $sum: "$tickets.quantity" },
        revenue: { $sum: { $multiply: ["$tickets.quantity", "$tickets.unitPrice"] } }
    })
    .sort({ ticketsSold: -1, _id: 1 })
    .project({ _id: 0, category: "$_id", ticketsSold: 1, revenue: 1 })

// Concerts with more than 80 percent of seats sold
db.orders.aggregate()
    .match({ status: "paid" })
    .unwind("$tickets")
    .group({ _id: "$concertId", ticketsSold: { $sum: "$tickets.quantity" } })
    .lookup({
        from: "concerts", localField: "_id",
        foreignField: "_id", as: "concert"
    })
    .unwind("$concert")
    .project({
        _id: 0, concert: "$concert.name", ticketsSold: 1,
        capacity: "$concert.capacity",
        occupancyPercent: { $multiply: [
            { $divide: ["$ticketsSold", "$concert.capacity"] }, 100
        ] }
    })
    .match({ occupancyPercent: { $gt: 80 } })
    .sort({ occupancyPercent: -1, concert: 1 })

// Paid orders grouped by total value in RON
db.orders.aggregate()
    .match({ status: "paid" })
    .unwind("$tickets")
    .group({
        _id: "$_id",
        orderTotal: { $sum: { $multiply: ["$tickets.quantity", "$tickets.unitPrice"] } }
    })
    .bucket({
        groupBy: "$orderTotal", boundaries: [0, 100, 200, 400],
        default: "400+", output: { orderCount: { $sum: 1 } }
    })
    .project({ _id: 0, orderValueBandRON: "$_id", orderCount: 1 })
