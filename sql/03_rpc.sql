-- Atomic seat booking RPC
-- Called as db.rpc("book_seat", {"p_lift_id": ..., "p_passenger_id": ...})
-- Returns the new booking row on success, or NULL if no seats available.

CREATE OR REPLACE FUNCTION book_seat(p_lift_id INT, p_passenger_id BIGINT)
RETURNS SETOF bookings
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_booking bookings;
BEGIN
    -- Decrement available_seats atomically; fail if already 0
    UPDATE lifts
    SET    available_seats = available_seats - 1
    WHERE  id = p_lift_id
      AND  status = 'active'
      AND  available_seats > 0;

    IF NOT FOUND THEN
        RETURN;  -- no seats, return empty
    END IF;

    INSERT INTO bookings (lift_id, passenger_id, status)
    VALUES (p_lift_id, p_passenger_id, 'confirmed')
    RETURNING * INTO v_booking;

    RETURN NEXT v_booking;
END;
$$;


-- Release a seat when a booking is cancelled
-- Called as db.rpc("release_seat", {"p_lift_id": ...})

CREATE OR REPLACE FUNCTION release_seat(p_lift_id INT)
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    UPDATE lifts
    SET    available_seats = available_seats + 1
    WHERE  id = p_lift_id
      AND  status = 'active'
      AND  available_seats < total_seats;
END;
$$;
