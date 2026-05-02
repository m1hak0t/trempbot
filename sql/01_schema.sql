-- TrempBot schema

CREATE TABLE campuses (
    id   SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE locations (
    id        SERIAL PRIMARY KEY,
    campus_id INT  NOT NULL REFERENCES campuses(id) ON DELETE CASCADE,
    name      TEXT NOT NULL,
    UNIQUE (campus_id, name)
);

CREATE TABLE users (
    telegram_id BIGINT PRIMARY KEY,
    first_name  TEXT NOT NULL,
    campus_id   INT  REFERENCES campuses(id),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE user_locations (
    user_id     BIGINT NOT NULL REFERENCES users(telegram_id) ON DELETE CASCADE,
    location_id INT    NOT NULL REFERENCES locations(id)      ON DELETE CASCADE,
    PRIMARY KEY (user_id, location_id)
);

CREATE TABLE lifts (
    id               SERIAL PRIMARY KEY,
    driver_id        BIGINT      NOT NULL REFERENCES users(telegram_id),
    destination_id   INT         NOT NULL REFERENCES locations(id),
    price            NUMERIC(8,2) NOT NULL CHECK (price >= 0),
    total_seats      INT         NOT NULL CHECK (total_seats BETWEEN 1 AND 6),
    available_seats  INT         NOT NULL CHECK (available_seats >= 0),
    departure_time   TIMESTAMPTZ NOT NULL,
    status           TEXT        NOT NULL DEFAULT 'active'
                                CHECK (status IN ('active', 'cancelled', 'expired')),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE bookings (
    id           SERIAL PRIMARY KEY,
    lift_id      INT         NOT NULL REFERENCES lifts(id)             ON DELETE CASCADE,
    passenger_id BIGINT      NOT NULL REFERENCES users(telegram_id),
    status       TEXT        NOT NULL DEFAULT 'confirmed'
                             CHECK (status IN ('confirmed', 'cancelled')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (lift_id, passenger_id)
);

-- Indexes for common queries
CREATE INDEX idx_lifts_destination_status    ON lifts(destination_id, status);
CREATE INDEX idx_lifts_driver                ON lifts(driver_id);
CREATE INDEX idx_bookings_passenger          ON bookings(passenger_id);
CREATE INDEX idx_user_locations_location     ON user_locations(location_id);
