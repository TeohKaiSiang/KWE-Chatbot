import test from "node:test";
import assert from "node:assert/strict";
import { parseSSEBuffer } from "./src/api/sse.js";

test("parses named SSE events", () => {
  const input =
    'event: token\ndata: {"token":"Hello"}\n\n' +
    'event: done\ndata: {}\n\n';
  const { events, remainder } = parseSSEBuffer(input);
  assert.deepEqual(events, [
    { event: "token", data: { token: "Hello" } },
    { event: "done", data: {} },
  ]);
  assert.equal(remainder, "");
});

test("keeps an incomplete event for the next network chunk", () => {
  const first = parseSSEBuffer('event: token\ndata: {"token":"Hel');
  assert.deepEqual(first.events, []);
  const second = parseSSEBuffer(first.remainder + 'lo"}\n\n');
  assert.deepEqual(second.events, [
    { event: "token", data: { token: "Hello" } },
  ]);
  assert.equal(second.remainder, "");
});

test("supports legacy unnamed data events", () => {
  const { events } = parseSSEBuffer('data: {"token":"legacy"}\n\n');
  assert.deepEqual(events, [
    { event: "message", data: { token: "legacy" } },
  ]);
});

test("ignores malformed events and continues", () => {
  const input =
    'event: token\ndata: not-json\n\n' +
    'event: token\ndata: {"token":"still works"}\n\n';
  const { events } = parseSSEBuffer(input);
  assert.deepEqual(events, [
    { event: "token", data: { token: "still works" } },
  ]);
});
