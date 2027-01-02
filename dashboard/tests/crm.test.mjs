// Run with Node 24 using node --test tests/crm.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { parseCSV } from "../src/lib/contact-csv.ts";
import { computeStage } from "../src/lib/workflow-stage.ts";

test("CSV preserves quoted fields and supports reordered headers and BOM", () => {
  const csv = '\uFEFFEmail,NAME,batch\r\na@example.org,"Lee, ""Jo""","One\r\nTwo"\r\nb@example.org,Sam';
  assert.deepEqual(parseCSV(csv), [
    { name: 'Lee, "Jo"', email: "a@example.org", batch: "One\r\nTwo" },
    { name: "Sam", email: "b@example.org", batch: "import" },
  ]);
});

test("malformed CSV cannot shift columns or import partial quoted data", () => {
  assert.throws(() => parseCSV('name,email\n"Lee,a@example.org'));
  assert.throws(() => parseCSV("name,email\nLee, Jo,a@example.org"));
  assert.deepEqual(parseCSV("name,batch\nLee,team"), []);
});

test("closed fallback distinguishes signed deals from losses", () => {
  const closed = { stage: "closed" };
  for (const status of ["signed", "verified"]) {
    assert.equal(computeStage(closed, null, [], [{ kind: "contract", status }]), "closed_won");
  }
  assert.equal(computeStage(closed, null, [], []), "closed_lost");
});

test("open fallback follows backend contract and meeting precedence", () => {
  const contact = { stage: "outreach", sent_count: 1 };
  const stage = (status, kind = "contract") =>
    computeStage(contact, { status: "open" }, [{ status: "proposed" }], [{ kind, status }]);
  assert.equal(stage("verified"), "closed_won");
  assert.equal(stage("signed"), "contracting");
  assert.equal(stage("draft"), "contracting");
  assert.equal(stage("expired"), "meeting");
  assert.equal(stage("verified", "nda"), "meeting");
});
