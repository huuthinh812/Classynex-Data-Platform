import { startPreferences } from './preferences.js';

const english = {
  title: "About Classynex",
  headline: "From learning events to analytics",
  intro: "Classynex simulates activity in a learning management system, from course enrollment to certification. The dashboard lets you track changes as they move through the data pipeline.",
  open: "Open dashboard",
  how: "Data flow",
  source: "Generate learning data",
  sourceDesc: "Airflow simulates the student journey and writes the data to PostgreSQL.",
  transfer: "Stream changes",
  transferDesc: "Debezium captures changes from PostgreSQL and publishes events to Kafka.",
  store: "Store for analytics",
  storeDesc: "A consumer normalizes events and loads them into ClickHouse for the dashboard to query.",
  use: "Explore the data",
  overview: "Track learning activity",
  overviewDesc: "See new students, enrollments and recorded revenue. Open the detailed breakdowns for exam pass rates, certificates and payment methods.",
  ask: "Ask questions about the data",
  askDesc: "When AI is enabled, ask questions in Vietnamese or English, then inspect the results table and the SQL that was run.",
  data: "Data source",
  dataDesc: "Student records are generated with Faker. Learning activity is simulated to demonstrate the LMS data flow.",
};
const fields = Array.from(document.querySelectorAll("[data-about]"), (element) => ({ element, vietnamese: element.textContent }));

startPreferences((language) => {
  document.title = language === "en" ? "About Classynex" : "Giới thiệu Classynex";
  fields.forEach(({ element, vietnamese }) => {
    element.textContent = language === "en" ? english[element.dataset.about] : vietnamese;
  });
});
