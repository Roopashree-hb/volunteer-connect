PRAGMA foreign_keys = ON;

CREATE TABLE activities (
	id INTEGER NOT NULL, 
	event_id INTEGER NOT NULL, 
	title VARCHAR(150) NOT NULL, 
	summary TEXT NOT NULL, 
	achievements TEXT, 
	challenges TEXT, 
	beneficiaries INTEGER NOT NULL, 
	created_by INTEGER NOT NULL, 
	is_published BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_beneficiary_count CHECK (beneficiaries >= 0), 
	FOREIGN KEY(created_by) REFERENCES users (id), 
	FOREIGN KEY(event_id) REFERENCES events (id), 
	UNIQUE (event_id)
);

CREATE TABLE activity_images (
	id INTEGER NOT NULL, 
	activity_id INTEGER NOT NULL, 
	image_path VARCHAR(255) NOT NULL, 
	caption VARCHAR(255), 
	uploaded_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(activity_id) REFERENCES activities (id)
);

CREATE TABLE attendance (
	id INTEGER NOT NULL, 
	registration_id INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	check_in DATETIME, 
	check_out DATETIME, 
	marked_by INTEGER, 
	remarks TEXT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_attendance_status CHECK (status IN ('pending', 'present', 'absent')), 
	CONSTRAINT valid_attendance_time CHECK (check_out IS NULL OR (check_in IS NOT NULL AND check_out >= check_in)), 
	FOREIGN KEY(marked_by) REFERENCES users (id), 
	FOREIGN KEY(registration_id) REFERENCES event_registrations (id), 
	UNIQUE (registration_id)
);

CREATE TABLE audit_logs (
	id INTEGER NOT NULL, 
	user_id INTEGER, 
	action VARCHAR(100) NOT NULL, 
	entity_type VARCHAR(50) NOT NULL, 
	entity_id INTEGER, 
	details TEXT, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE availability (
	id INTEGER NOT NULL, 
	volunteer_id INTEGER NOT NULL, 
	day VARCHAR(15) NOT NULL, 
	start_time TIME NOT NULL, 
	end_time TIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_availability_day CHECK (day IN ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')), 
	CONSTRAINT valid_availability_time CHECK (end_time > start_time), 
	FOREIGN KEY(volunteer_id) REFERENCES volunteers (id), 
	CONSTRAINT unique_availability UNIQUE (volunteer_id, day, start_time, end_time)
);

CREATE TABLE certificates (
	id INTEGER NOT NULL, 
	attendance_id INTEGER NOT NULL, 
	certificate_number VARCHAR(50) NOT NULL, 
	volunteer_name VARCHAR(100) NOT NULL, 
	event_name VARCHAR(150) NOT NULL, 
	event_date DATE NOT NULL, 
	volunteering_hours FLOAT NOT NULL, 
	file_path VARCHAR(255), 
	issued_at DATETIME NOT NULL, 
	is_valid BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_certificate_hours CHECK (volunteering_hours > 0), 
	FOREIGN KEY(attendance_id) REFERENCES attendance (id), 
	UNIQUE (attendance_id), 
	UNIQUE (certificate_number)
);

CREATE TABLE event_categories (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	description TEXT, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE event_registrations (
	id INTEGER NOT NULL, 
	event_id INTEGER NOT NULL, 
	volunteer_id INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	applied_at DATETIME NOT NULL, 
	reviewed_at DATETIME, 
	reviewed_by INTEGER, 
	withdrawn_at DATETIME, 
	remarks TEXT, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_registration_status CHECK (status IN ('pending', 'approved', 'rejected', 'withdrawn')), 
	FOREIGN KEY(event_id) REFERENCES events (id), 
	FOREIGN KEY(reviewed_by) REFERENCES users (id), 
	FOREIGN KEY(volunteer_id) REFERENCES volunteers (id), 
	CONSTRAINT unique_event_registration UNIQUE (event_id, volunteer_id)
);

CREATE TABLE event_skills (
	event_id INTEGER NOT NULL, 
	skill_id INTEGER NOT NULL, 
	PRIMARY KEY (event_id, skill_id), 
	FOREIGN KEY(event_id) REFERENCES events (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE events (
	id INTEGER NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	description TEXT NOT NULL, 
	category_id INTEGER NOT NULL, 
	start_datetime DATETIME NOT NULL, 
	end_datetime DATETIME NOT NULL, 
	registration_deadline DATETIME NOT NULL, 
	location VARCHAR(255) NOT NULL, 
	capacity INTEGER NOT NULL, 
	coordinator VARCHAR(100) NOT NULL, 
	image VARCHAR(255), 
	status VARCHAR(20) NOT NULL, 
	created_by INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	cancellation_reason TEXT, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_event_status CHECK (status IN ('draft', 'upcoming', 'ongoing', 'completed', 'cancelled')), 
	CONSTRAINT valid_event_capacity CHECK (capacity > 0), 
	CONSTRAINT valid_event_duration CHECK (end_datetime > start_datetime), 
	CONSTRAINT valid_registration_deadline CHECK (registration_deadline <= start_datetime), 
	FOREIGN KEY(category_id) REFERENCES event_categories (id), 
	FOREIGN KEY(created_by) REFERENCES users (id)
);

CREATE TABLE feedback (
	id INTEGER NOT NULL, 
	registration_id INTEGER NOT NULL, 
	rating INTEGER NOT NULL, 
	comments TEXT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_feedback_rating CHECK (rating BETWEEN 1 AND 5), 
	FOREIGN KEY(registration_id) REFERENCES event_registrations (id), 
	UNIQUE (registration_id)
);

CREATE TABLE interests (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE ngo_profiles (
	user_id INTEGER NOT NULL, 
	ngo_name VARCHAR(150) NOT NULL, 
	registration_number VARCHAR(100), 
	tagline VARCHAR(255), 
	about TEXT, 
	mission TEXT, 
	vision TEXT, 
	email VARCHAR(150), 
	phone VARCHAR(20), 
	address TEXT, 
	logo VARCHAR(255), 
	hero_image VARCHAR(255), 
	website_url VARCHAR(255), 
	facebook_url VARCHAR(255), 
	instagram_url VARCHAR(255), 
	linkedin_url VARCHAR(255), 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (registration_number)
);

CREATE TABLE ngo_settings (
	id INTEGER NOT NULL, 
	ngo_name VARCHAR(150) NOT NULL, 
	tagline VARCHAR(255), 
	about TEXT, 
	mission TEXT, 
	vision TEXT, 
	email VARCHAR(150), 
	phone VARCHAR(20), 
	address TEXT, 
	logo VARCHAR(255), 
	hero_image VARCHAR(255), 
	website_url VARCHAR(255), 
	facebook_url VARCHAR(255), 
	instagram_url VARCHAR(255), 
	linkedin_url VARCHAR(255), 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT single_ngo_settings CHECK (id = 1)
);

CREATE TABLE ngo_volunteer_blocks (
	ngo_id INTEGER NOT NULL, 
	volunteer_id INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (ngo_id, volunteer_id), 
	FOREIGN KEY(ngo_id) REFERENCES users (id), 
	FOREIGN KEY(volunteer_id) REFERENCES volunteers (id)
);

CREATE TABLE notifications (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	event_id INTEGER, 
	title VARCHAR(150) NOT NULL, 
	message TEXT NOT NULL, 
	notification_type VARCHAR(50) NOT NULL, 
	is_read BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	read_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(event_id) REFERENCES events (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE skills (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE users (
	id INTEGER NOT NULL, 
	full_name VARCHAR(100) NOT NULL, 
	email VARCHAR(150) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT valid_user_role CHECK (role IN ('admin', 'volunteer'))
);

CREATE TABLE volunteer_interests (
	volunteer_id INTEGER NOT NULL, 
	interest_id INTEGER NOT NULL, 
	PRIMARY KEY (volunteer_id, interest_id), 
	FOREIGN KEY(interest_id) REFERENCES interests (id), 
	FOREIGN KEY(volunteer_id) REFERENCES volunteers (id)
);

CREATE TABLE volunteer_skills (
	volunteer_id INTEGER NOT NULL, 
	skill_id INTEGER NOT NULL, 
	PRIMARY KEY (volunteer_id, skill_id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id), 
	FOREIGN KEY(volunteer_id) REFERENCES volunteers (id)
);

CREATE TABLE volunteers (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	phone VARCHAR(20) NOT NULL, 
	date_of_birth DATE NOT NULL, 
	address TEXT NOT NULL, 
	profile_photo VARCHAR(255), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (user_id)
);

CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);

CREATE INDEX ix_event_registrations_event_id ON event_registrations (event_id);

CREATE INDEX ix_event_registrations_volunteer_id ON event_registrations (volunteer_id);

CREATE INDEX ix_events_end_datetime ON events (end_datetime);

CREATE INDEX ix_events_start_datetime ON events (start_datetime);

CREATE INDEX ix_notifications_created_at ON notifications (created_at);

CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE UNIQUE INDEX ix_users_email ON users (email);

