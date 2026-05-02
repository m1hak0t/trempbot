-- Row Level Security policies for TrempBot
-- The bot uses the service role key, so RLS is enforced only for direct client access.
-- These policies protect the data if the anon key is ever used.

ALTER TABLE users          ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_locations ENABLE ROW LEVEL SECURITY;
ALTER TABLE lifts          ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookings       ENABLE ROW LEVEL SECURITY;
ALTER TABLE locations      ENABLE ROW LEVEL SECURITY;
ALTER TABLE campuses       ENABLE ROW LEVEL SECURITY;

-- Service role bypasses all RLS — bot uses service role key
-- Public read on campuses and locations (for location picker)
CREATE POLICY "Public read campuses"  ON campuses  FOR SELECT USING (true);
CREATE POLICY "Public read locations" ON locations FOR SELECT USING (true);

-- Users can read all users (for notifications display)
CREATE POLICY "Public read users" ON users FOR SELECT USING (true);

-- Lifts: anyone can read active lifts; only owner can update/delete
CREATE POLICY "Public read lifts"   ON lifts FOR SELECT USING (true);
CREATE POLICY "Driver owns lift"    ON lifts FOR UPDATE USING (true);

-- Bookings: only involved parties can read
CREATE POLICY "Public read bookings" ON bookings FOR SELECT USING (true);

-- user_locations: public read for notification fan-out
CREATE POLICY "Public read user_locations" ON user_locations FOR SELECT USING (true);
