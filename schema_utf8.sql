CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(50) NOT NULL, 
	email VARCHAR(255) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role VARCHAR(8) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	full_name VARCHAR(100), 
	phone_number VARCHAR(20), 
	date_of_birth DATE, 
	gender VARCHAR(6), 
	token_version INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, group_id INTEGER REFERENCES work_groups(id), 
	PRIMARY KEY (id), 
	UNIQUE (username), 
	UNIQUE (email)
);
CREATE TABLE analytics (
	id INTEGER NOT NULL, 
	date DATETIME NOT NULL, 
	visits INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_analytics_date ON analytics (date);
CREATE TABLE categories (
	id VARCHAR(36) NOT NULL, 
	parent_id VARCHAR(36), 
	name VARCHAR(255) NOT NULL, 
	slug VARCHAR(255) NOT NULL, 
	description TEXT, 
	image_url VARCHAR(1024), 
	is_active BOOLEAN NOT NULL, 
	sort_order INTEGER NOT NULL, 
	seo_title VARCHAR(255), 
	seo_description VARCHAR(512), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(parent_id) REFERENCES categories (id)
);
CREATE UNIQUE INDEX ix_categories_slug ON categories (slug);
CREATE INDEX ix_categories_name ON categories (name);
CREATE INDEX ix_categories_parent_id ON categories (parent_id);
CREATE TABLE attributes (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	type VARCHAR(50) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_attributes_name ON attributes (name);
CREATE TABLE stock_notification_settings (
	id VARCHAR(36) NOT NULL, 
	delay_duration INTEGER, 
	email_enabled BOOLEAN, 
	sms_enabled BOOLEAN, 
	email_subject_ar VARCHAR(255), 
	email_subject_en VARCHAR(255), 
	email_body_ar TEXT, 
	email_body_en TEXT, 
	sms_body_ar TEXT, 
	sms_body_en TEXT, 
	show_discount_code BOOLEAN, 
	updated_at DATETIME, 
	PRIMARY KEY (id)
);
CREATE TABLE custom_field_definitions (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	"key" VARCHAR(255) NOT NULL, 
	type VARCHAR(50) NOT NULL, 
	options TEXT, 
	is_required BOOLEAN, 
	sort_order INTEGER, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_custom_field_definitions_key ON custom_field_definitions ("key");
CREATE TABLE warehouses (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	location VARCHAR(255) NOT NULL, 
	branch_type VARCHAR(9) NOT NULL, 
	priority_index INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, name_en TEXT, country TEXT DEFAULT '╪º┘ä╪│╪╣┘ê╪»┘è╪⌐', city TEXT, district TEXT, street TEXT, latitude REAL, longitude REAL, 
	PRIMARY KEY (id)
);
CREATE TABLE customers (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(255), 
	mobile VARCHAR(20), 
	country VARCHAR(100) NOT NULL, 
	city VARCHAR(100), 
	customer_type VARCHAR(10) NOT NULL, 
	gender VARCHAR(6), 
	dob DATETIME, 
	channel VARCHAR(50) NOT NULL, 
	points INTEGER NOT NULL, 
	total_orders INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, deleted_at DATETIME NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE customer_groups (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	criteria JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_customer_groups_id ON customer_groups (id);
CREATE TABLE coupons (
	id INTEGER NOT NULL, 
	code VARCHAR NOT NULL, 
	discount_type VARCHAR(12) NOT NULL, 
	value FLOAT NOT NULL, 
	min_spend FLOAT NOT NULL, 
	usage_limit INTEGER, 
	used_count INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	valid_from DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	valid_until DATETIME, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, description VARCHAR(255), max_discount_value FLOAT, free_shipping BOOLEAN DEFAULT 0, min_purchase_amount FLOAT DEFAULT 0, usage_limit_per_user INTEGER, applicable_to VARCHAR(20) DEFAULT 'all', exclude_discounted_products BOOLEAN DEFAULT 0, sales_channels JSON DEFAULT '{}', 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_coupons_code ON coupons (code);
CREATE INDEX ix_coupons_id ON coupons (id);
CREATE TABLE automatic_discounts (
	id INTEGER NOT NULL, 
	name VARCHAR NOT NULL, 
	discount_type VARCHAR(12) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	configuration JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_automatic_discounts_id ON automatic_discounts (id);
CREATE TABLE store_settings (
	id INTEGER NOT NULL, 
	store_name VARCHAR(255) NOT NULL, 
	logo_url VARCHAR(500), 
	support_email VARCHAR(255), 
	support_phone VARCHAR(50), 
	iban VARCHAR(100), 
	vat_id VARCHAR(50), 
	tax_inclusive BOOLEAN NOT NULL, 
	tax_rate FLOAT NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, is_vat_enabled BOOLEAN DEFAULT 0, prices_include_vat BOOLEAN DEFAULT 0, apply_vat_to_shipping BOOLEAN DEFAULT 0, display_prices_with_vat BOOLEAN DEFAULT 0, default_tax_rate FLOAT DEFAULT 0.0, staff_notifications JSON DEFAULT '{}', staff_emails JSON DEFAULT '[]', is_question_customer_notification_enabled BOOLEAN DEFAULT 0, is_question_merchant_notification_enabled BOOLEAN DEFAULT 0, question_notification_email VARCHAR(255), store_desc VARCHAR(500), commercial_activity_type VARCHAR(50), commercial_name VARCHAR(255), commercial_registration_number VARCHAR(50), commercial_registration_name VARCHAR(255), is_manager_owner BOOLEAN DEFAULT 1, owner_name VARCHAR(100), owner_phone VARCHAR(50), show_address_in_storefront BOOLEAN DEFAULT 0, use_google_maps_location BOOLEAN DEFAULT 0, timezone VARCHAR(50), address_street VARCHAR(255), address_city VARCHAR(100), address_country VARCHAR(100), address_lat FLOAT, address_lng FLOAT, national_id VARCHAR(50), branches_count INTEGER, employees_count INTEGER, electronic_activity VARCHAR(100), electronic_activity_type VARCHAR(100), national_id_image VARCHAR(500), tax_certificate_image VARCHAR(500), freelance_certificate_image VARCHAR(500), ecommerce_auth_certificate_image VARCHAR(500), bank_certificate_image VARCHAR(500), activity_license_image VARCHAR(500), commercial_registration_image_url VARCHAR(500), maintenance_mode_enabled BOOLEAN DEFAULT 0, maintenance_type VARCHAR(50) DEFAULT 'fully_closed', maintenance_period_type VARCHAR(50) DEFAULT 'unlimited', maintenance_minutes INTEGER, maintenance_hours INTEGER, maintenance_start_at TIMESTAMP, maintenance_end_at TIMESTAMP, maintenance_show_countdown BOOLEAN DEFAULT 0, maintenance_title_ar VARCHAR(255), maintenance_title_en VARCHAR(255), maintenance_message_ar VARCHAR(1000), maintenance_message_en VARCHAR(1000), maintenance_daily_schedule JSON DEFAULT '{}', primary_color VARCHAR(7) DEFAULT '#4f46e5', secondary_color VARCHAR(7) DEFAULT '#f8fafc', logo_ar_url VARCHAR(500), logo_en_url VARCHAR(500), favicon_url VARCHAR(500), cover_image_url VARCHAR(500), copyright_text_ar VARCHAR(500), copyright_text_en VARCHAR(500), browser_title VARCHAR(255), social_instagram VARCHAR(500), social_facebook VARCHAR(500), social_twitter VARCHAR(500), social_tiktok VARCHAR(500), social_snapchat VARCHAR(500), social_maroof VARCHAR(500), social_website VARCHAR(500), menu_show_home BOOLEAN DEFAULT 1, menu_show_all_products BOOLEAN DEFAULT 1, menu_show_all_categories BOOLEAN DEFAULT 1, seo_title_ar VARCHAR(255), seo_title_en VARCHAR(255), seo_desc_ar VARCHAR(500), seo_desc_en VARCHAR(500), 
	PRIMARY KEY (id)
);
CREATE TABLE payment_configs (
	id INTEGER NOT NULL, 
	provider_name VARCHAR(100) NOT NULL, 
	display_name VARCHAR(100) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	config JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (provider_name)
);
CREATE TABLE shipping_rules (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	zone VARCHAR(100) NOT NULL, 
	condition_type VARCHAR(12) NOT NULL, 
	condition_value FLOAT NOT NULL, 
	cost FLOAT NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE store_languages (
	id INTEGER NOT NULL, 
	code VARCHAR(10) NOT NULL, 
	name VARCHAR(50) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	is_default BOOLEAN NOT NULL, 
	flag_code VARCHAR(10), 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);
CREATE TABLE store_currencies (
	id INTEGER NOT NULL, 
	code VARCHAR(10) NOT NULL, 
	name VARCHAR(50) NOT NULL, 
	symbol VARCHAR(10) NOT NULL, 
	exchange_rate FLOAT NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	is_default BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);
CREATE TABLE checkout_configs (
	id INTEGER NOT NULL, 
	address_collection_method VARCHAR(19) NOT NULL, 
	enable_apple_pay_quick BOOLEAN NOT NULL, 
	enable_sms_login BOOLEAN NOT NULL, 
	enable_email_login BOOLEAN NOT NULL, 
	is_email_mandatory BOOLEAN NOT NULL, 
	enable_whatsapp_login BOOLEAN NOT NULL, 
	show_apple_pay_on_other_browsers BOOLEAN NOT NULL, 
	enable_stacked_discounts BOOLEAN NOT NULL, 
	allow_guest_checkout BOOLEAN NOT NULL, 
	enabled_payment_methods JSON NOT NULL, 
	enable_customer_notes BOOLEAN NOT NULL, 
	enable_one_step_checkout BOOLEAN NOT NULL, 
	show_pickup_items BOOLEAN NOT NULL, 
	allow_b2b_checkout BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE gifting_configs (
	id INTEGER NOT NULL, 
	is_enabled BOOLEAN NOT NULL, 
	enable_custom_message BOOLEAN NOT NULL, 
	price_visible BOOLEAN NOT NULL, 
	service_fee FLOAT NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE invoice_configs (
	id INTEGER NOT NULL, 
	create_invoice_automatically BOOLEAN NOT NULL, 
	email_invoice_to_admin BOOLEAN NOT NULL, 
	email_invoice_to_customer BOOLEAN NOT NULL, 
	show_qr_code BOOLEAN NOT NULL, 
	show_barcode BOOLEAN NOT NULL, 
	show_order_status BOOLEAN NOT NULL, 
	show_expected_delivery BOOLEAN NOT NULL, 
	show_sku BOOLEAN NOT NULL, 
	show_product_image BOOLEAN NOT NULL, 
	show_weight BOOLEAN NOT NULL, 
	show_discount_code BOOLEAN NOT NULL, 
	show_tax_number BOOLEAN NOT NULL, 
	show_product_description BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE security_settings (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	two_factor_enabled BOOLEAN NOT NULL, 
	export_password_protection BOOLEAN NOT NULL, 
	otp_method VARCHAR(5) NOT NULL, 
	session_policy VARCHAR(6) NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE TABLE products (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	description TEXT, 
	product_type VARCHAR(20) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	category_id VARCHAR(36), 
	brand_id VARCHAR(36), 
	taxable BOOLEAN NOT NULL, 
	page_title VARCHAR(255), 
	meta_description VARCHAR(512), 
	slug VARCHAR(255) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, weight REAL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(category_id) REFERENCES categories (id)
);
CREATE INDEX ix_products_status ON products (status);
CREATE UNIQUE INDEX ix_products_slug ON products (slug);
CREATE INDEX ix_products_name ON products (name);
CREATE INDEX ix_products_category_id ON products (category_id);
CREATE INDEX ix_products_brand_id ON products (brand_id);
CREATE TABLE attribute_values (
	id VARCHAR(36) NOT NULL, 
	attribute_id VARCHAR(36) NOT NULL, 
	value VARCHAR(255) NOT NULL, 
	meta VARCHAR(255), 
	sort_order INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(attribute_id) REFERENCES attributes (id)
);
CREATE INDEX ix_attribute_values_attribute_id ON attribute_values (attribute_id);
CREATE TABLE transfer_requests (
	id INTEGER NOT NULL, 
	source_wh_id INTEGER NOT NULL, 
	destination_wh_id INTEGER NOT NULL, 
	status VARCHAR(8) NOT NULL, 
	items JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(source_wh_id) REFERENCES warehouses (id), 
	FOREIGN KEY(destination_wh_id) REFERENCES warehouses (id)
);
CREATE TABLE stock_takings (
	id INTEGER NOT NULL, 
	warehouse_id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	type VARCHAR(50) NOT NULL, 
	status VARCHAR(9) NOT NULL, 
	notes TEXT, 
	completed_at VARCHAR(50), 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(warehouse_id) REFERENCES warehouses (id)
);
CREATE TABLE abandoned_carts (
	id INTEGER NOT NULL, 
	customer_id INTEGER, 
	customer_group_id INTEGER, 
	items JSON NOT NULL, 
	recovery_status VARCHAR(50) NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(customer_id) REFERENCES customers (id), 
	FOREIGN KEY(customer_group_id) REFERENCES customer_groups (id)
);
CREATE TABLE affiliates (
	id INTEGER NOT NULL, 
	name VARCHAR NOT NULL, 
	unique_code VARCHAR NOT NULL, 
	commission_rate FLOAT NOT NULL, 
	total_earnings FLOAT NOT NULL, 
	user_id INTEGER, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (unique_code), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX ix_affiliates_id ON affiliates (id);
CREATE TABLE campaigns (
	id INTEGER NOT NULL, 
	name VARCHAR NOT NULL, 
	message VARCHAR NOT NULL, 
	scheduled_at DATETIME, 
	status VARCHAR NOT NULL, 
	group_id INTEGER, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, channel VARCHAR DEFAULT 'sms', subject VARCHAR(255), sent_count INTEGER DEFAULT 0, cost REAL DEFAULT 0.0, 
	PRIMARY KEY (id), 
	FOREIGN KEY(group_id) REFERENCES customer_groups (id)
);
CREATE INDEX ix_campaigns_id ON campaigns (id);
CREATE TABLE product_variants (
	id VARCHAR(36) NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	sku VARCHAR(64) NOT NULL, 
	barcode VARCHAR(64), 
	price FLOAT NOT NULL, 
	cost_price FLOAT, 
	compare_at_price FLOAT, 
	quantity INTEGER NOT NULL, 
	weight FLOAT, 
	options TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_variant_sku UNIQUE (sku), 
	FOREIGN KEY(product_id) REFERENCES products (id)
);
CREATE INDEX ix_product_variants_quantity ON product_variants (quantity);
CREATE UNIQUE INDEX ix_product_variants_sku ON product_variants (sku);
CREATE INDEX ix_product_variants_product_id ON product_variants (product_id);
CREATE TABLE product_images (
	id VARCHAR(36) NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	image_url VARCHAR(1024) NOT NULL, 
	alt_text VARCHAR(255), 
	is_main BOOLEAN NOT NULL, 
	display_order INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id)
);
CREATE INDEX ix_product_images_product_id ON product_images (product_id);
CREATE TABLE product_options (
	id VARCHAR(36) NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	"values" TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id)
);
CREATE INDEX ix_product_options_product_id ON product_options (product_id);
CREATE TABLE product_reviews (
	id VARCHAR(36) NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	customer_name VARCHAR(255) NOT NULL, 
	rating INTEGER NOT NULL, 
	comment TEXT, 
	status VARCHAR(20), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id)
);
CREATE INDEX ix_product_reviews_product_id ON product_reviews (product_id);
CREATE INDEX ix_product_reviews_status ON product_reviews (status);
CREATE TABLE product_questions (
	id VARCHAR(36) NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	customer_name VARCHAR(255) NOT NULL, 
	question_text TEXT NOT NULL, 
	answer_text TEXT, 
	status VARCHAR(20), 
	created_at DATETIME NOT NULL, 
	answered_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id)
);
CREATE INDEX ix_product_questions_status ON product_questions (status);
CREATE INDEX ix_product_questions_product_id ON product_questions (product_id);
CREATE TABLE stock_notifications (
	id VARCHAR(36) NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	customer_id INTEGER, 
	name VARCHAR(255), 
	email VARCHAR(255), 
	phone VARCHAR(50), 
	status VARCHAR(20), 
	created_at DATETIME NOT NULL, 
	sent_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id), 
	FOREIGN KEY(customer_id) REFERENCES customers (id)
);
CREATE INDEX ix_stock_notifications_product_id ON stock_notifications (product_id);
CREATE INDEX ix_stock_notifications_status ON stock_notifications (status);
CREATE TABLE product_custom_field_values (
	id VARCHAR(36) NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	field_id VARCHAR(36) NOT NULL, 
	value TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id), 
	FOREIGN KEY(field_id) REFERENCES custom_field_definitions (id)
);
CREATE INDEX ix_product_custom_field_values_field_id ON product_custom_field_values (field_id);
CREATE INDEX ix_product_custom_field_values_product_id ON product_custom_field_values (product_id);
CREATE TABLE orders (
	id INTEGER NOT NULL, 
	customer_id INTEGER NOT NULL, 
	status VARCHAR(15) NOT NULL, 
	payment_status VARCHAR(50) NOT NULL, 
	payment_method VARCHAR(50) NOT NULL, 
	shipping_company VARCHAR(100), 
	shipping_cost FLOAT NOT NULL, 
	tax_amount FLOAT NOT NULL, 
	total_amount FLOAT NOT NULL, 
	is_draft BOOLEAN NOT NULL, 
	affiliate_id INTEGER, 
	discount_detail JSON NOT NULL, 
	payment_details JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(customer_id) REFERENCES customers (id), 
	FOREIGN KEY(affiliate_id) REFERENCES affiliates (id)
);
CREATE TABLE IF NOT EXISTS "inventory_items" (
	id INTEGER NOT NULL, 
	variant_id VARCHAR(36) NOT NULL, 
	warehouse_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_variant_warehouse UNIQUE (variant_id, warehouse_id), 
	FOREIGN KEY(variant_id) REFERENCES product_variants (id), 
	FOREIGN KEY(warehouse_id) REFERENCES warehouses (id)
);
CREATE TABLE IF NOT EXISTS "stock_movements" (
	id INTEGER NOT NULL, 
	variant_id VARCHAR(36) NOT NULL, 
	warehouse_id INTEGER NOT NULL, 
	qty_change INTEGER NOT NULL, 
	reason VARCHAR(15) NOT NULL, 
	related_id INTEGER, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(variant_id) REFERENCES product_variants (id), 
	FOREIGN KEY(warehouse_id) REFERENCES warehouses (id)
);
CREATE TABLE IF NOT EXISTS "stock_taking_items" (
	id INTEGER NOT NULL, 
	stock_taking_id INTEGER NOT NULL, 
	variant_id VARCHAR(36) NOT NULL, 
	expected_qty INTEGER NOT NULL, 
	counted_qty INTEGER, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(stock_taking_id) REFERENCES stock_takings (id), 
	FOREIGN KEY(variant_id) REFERENCES product_variants (id)
);
CREATE TABLE order_status_history (
	id INTEGER NOT NULL, 
	order_id INTEGER NOT NULL, 
	old_status VARCHAR(50), 
	new_status VARCHAR(50) NOT NULL, 
	changed_by VARCHAR(100), 
	created_at VARCHAR(50) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(order_id) REFERENCES orders (id)
);
CREATE TABLE order_items (
	id INTEGER NOT NULL, 
	order_id INTEGER NOT NULL, 
	variant_id VARCHAR(36) NOT NULL, 
	quantity INTEGER NOT NULL, 
	unit_price FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(order_id) REFERENCES orders (id), 
	FOREIGN KEY(variant_id) REFERENCES product_variants (id)
);
CREATE TABLE shipping_addresses (
	id INTEGER NOT NULL, 
	order_id INTEGER NOT NULL, 
	address_lines TEXT NOT NULL, 
	latitude FLOAT, 
	longitude FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (order_id), 
	FOREIGN KEY(order_id) REFERENCES orders (id)
);
CREATE TABLE order_settings (
	id INTEGER NOT NULL, 
	is_guest_checkout_enabled BOOLEAN NOT NULL, 
	auto_complete_paid_orders BOOLEAN NOT NULL, 
	auto_ready_paid_orders BOOLEAN NOT NULL, 
	enable_reorder BOOLEAN NOT NULL, 
	min_order_limit_enabled BOOLEAN NOT NULL, 
	min_order_limit FLOAT NOT NULL, 
	max_order_limit_enabled BOOLEAN NOT NULL, 
	max_order_limit FLOAT NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE product_settings (
	id INTEGER NOT NULL, 
	show_similar_products BOOLEAN NOT NULL, 
	return_cancelled_quantity BOOLEAN NOT NULL, 
	show_similar_on_product_page BOOLEAN NOT NULL, 
	similar_products_limit INTEGER NOT NULL, 
	show_low_stock_warning BOOLEAN NOT NULL, 
	low_stock_threshold INTEGER NOT NULL, 
	set_max_quantity_per_cart BOOLEAN NOT NULL, 
	max_quantity_per_cart INTEGER NOT NULL, 
	show_purchase_count BOOLEAN NOT NULL, 
	min_purchase_count_to_show INTEGER NOT NULL, 
	show_out_of_stock_at_end BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE shipping_constraints (
	id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	shipping_company_ids JSON NOT NULL, 
	custom_error_message VARCHAR(500), 
	is_custom_error_enabled BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE shipping_constraint_conditions (
	id INTEGER NOT NULL, 
	constraint_id INTEGER NOT NULL, 
	type VARCHAR(50) NOT NULL, 
	operator VARCHAR(20), 
	value JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(constraint_id) REFERENCES shipping_constraints (id)
);
CREATE TABLE payment_constraints (
	id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	payment_method_ids JSON NOT NULL, 
	custom_error_message VARCHAR(500), 
	is_custom_error_enabled BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE payment_constraint_conditions (
	id INTEGER NOT NULL, 
	constraint_id INTEGER NOT NULL, 
	type VARCHAR(50) NOT NULL, 
	operator VARCHAR(20), 
	value JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(constraint_id) REFERENCES payment_constraints (id)
);
CREATE TABLE country_taxes (
	id INTEGER NOT NULL, 
	country_code VARCHAR(10) NOT NULL, 
	country_name VARCHAR(100) NOT NULL, 
	tax_number VARCHAR(50), 
	tax_rate FLOAT NOT NULL, 
	vat_certificate_url VARCHAR(500), 
	display_tax_number_in_footer BOOLEAN NOT NULL, 
	display_vat_certificate_in_footer BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE notification_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id INTEGER DEFAULT 1,
            event_type VARCHAR(50) NOT NULL,
            channel VARCHAR(20) NOT NULL,
            is_enabled BOOLEAN DEFAULT 1,
            message_template_ar TEXT,
            message_template_en TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
CREATE TABLE sqlite_sequence(name,seq);
CREATE TABLE legal_pages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug VARCHAR(50) NOT NULL UNIQUE,
                    title_ar VARCHAR(255) NOT NULL,
                    title_en VARCHAR(255) NOT NULL,
                    content_ar TEXT,
                    content_en TEXT,
                    is_visible BOOLEAN DEFAULT 1,
                    is_customer_visible BOOLEAN DEFAULT 1,
                    locations JSON DEFAULT '["footer"]',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
CREATE INDEX ix_legal_pages_slug ON legal_pages (slug);
CREATE TABLE work_groups (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	permissions JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);
CREATE TABLE messaging_wallets (
	id INTEGER NOT NULL, 
	sms_balance INTEGER NOT NULL, 
	whatsapp_balance INTEGER NOT NULL, 
	sms_provider VARCHAR(50), 
	sms_provider_config JSON, 
	whatsapp_provider VARCHAR(50), 
	whatsapp_provider_config JSON, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_messaging_wallets_id ON messaging_wallets (id);
CREATE TABLE message_logs (
	id INTEGER NOT NULL, 
	campaign_id INTEGER NOT NULL, 
	recipient_phone VARCHAR(20) NOT NULL, 
	channel VARCHAR(8) NOT NULL, 
	status VARCHAR(9) NOT NULL, 
	provider_message_id VARCHAR(100), 
	error_message VARCHAR(500), 
	sent_at DATETIME, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(campaign_id) REFERENCES campaigns (id)
);
CREATE INDEX ix_message_logs_id ON message_logs (id);
CREATE TABLE wallet_transactions (
	id INTEGER NOT NULL, 
	wallet_id INTEGER NOT NULL, 
	transaction_type VARCHAR(9) NOT NULL, 
	channel VARCHAR(8) NOT NULL, 
	amount INTEGER NOT NULL, 
	cost_sar FLOAT NOT NULL, 
	description VARCHAR(500) NOT NULL, 
	reference_id VARCHAR(100), 
	balance_after INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(wallet_id) REFERENCES messaging_wallets (id)
);
CREATE INDEX ix_wallet_transactions_id ON wallet_transactions (id);
CREATE TABLE coupon_categories (
	coupon_id INTEGER NOT NULL, 
	category_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (coupon_id, category_id), 
	FOREIGN KEY(coupon_id) REFERENCES coupons (id) ON DELETE CASCADE
);
CREATE TABLE coupon_products (
	coupon_id INTEGER NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (coupon_id, product_id), 
	FOREIGN KEY(coupon_id) REFERENCES coupons (id) ON DELETE CASCADE
);
CREATE TABLE bundle_offers (
	id INTEGER NOT NULL, 
	name_ar VARCHAR(100) NOT NULL, 
	name_en VARCHAR(100), 
	description_ar TEXT, 
	description_en TEXT, 
	offer_type VARCHAR(12) NOT NULL, 
	discount_value FLOAT, 
	valid_from DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	valid_until DATETIME, 
	is_active BOOLEAN NOT NULL, 
	trigger_type VARCHAR(30) NOT NULL, 
	trigger_quantity INTEGER NOT NULL, 
	reward_quantity INTEGER, 
	exclude_discounted BOOLEAN NOT NULL, 
	usage_limit INTEGER, 
	usage_limit_per_user INTEGER, 
	used_count INTEGER NOT NULL, 
	sales_channels JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_bundle_offers_id ON bundle_offers (id);
CREATE TABLE bundle_trigger_products (
	bundle_id INTEGER NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (bundle_id, product_id), 
	FOREIGN KEY(bundle_id) REFERENCES bundle_offers (id) ON DELETE CASCADE
);
CREATE TABLE bundle_trigger_categories (
	bundle_id INTEGER NOT NULL, 
	category_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (bundle_id, category_id), 
	FOREIGN KEY(bundle_id) REFERENCES bundle_offers (id) ON DELETE CASCADE
);
CREATE TABLE bundle_reward_products (
	bundle_id INTEGER NOT NULL, 
	product_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (bundle_id, product_id), 
	FOREIGN KEY(bundle_id) REFERENCES bundle_offers (id) ON DELETE CASCADE
);
CREATE TABLE loyalty_config (
	id INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	program_name_ar VARCHAR(100) NOT NULL, 
	program_name_en VARCHAR(100), 
	points_per_riyal FLOAT NOT NULL, 
	earning_channels JSON NOT NULL, 
	redemption_min_points INTEGER NOT NULL, 
	points_expiry_days INTEGER, 
	content_title_ar VARCHAR(255), 
	content_title_en VARCHAR(255), 
	content_body_ar TEXT, 
	content_body_en TEXT, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_loyalty_config_id ON loyalty_config (id);
CREATE TABLE loyalty_redemption_rules (
	id INTEGER NOT NULL, 
	name_ar VARCHAR(100) NOT NULL, 
	name_en VARCHAR(100), 
	points_required INTEGER NOT NULL, 
	discount_value FLOAT NOT NULL, 
	discount_type VARCHAR(12) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	sort_order INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_loyalty_redemption_rules_id ON loyalty_redemption_rules (id);
CREATE TABLE loyalty_point_transactions (
	id INTEGER NOT NULL, 
	customer_id INTEGER NOT NULL, 
	points INTEGER NOT NULL, 
	transaction_type VARCHAR(8) NOT NULL, 
	source VARCHAR(10) NOT NULL, 
	reference_id VARCHAR(100), 
	note VARCHAR(255), 
	balance_after INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(customer_id) REFERENCES customers (id)
);
CREATE INDEX ix_loyalty_point_transactions_id ON loyalty_point_transactions (id);
CREATE INDEX ix_loyalty_point_transactions_customer_id ON loyalty_point_transactions (customer_id);
CREATE TABLE landing_templates (
	id INTEGER NOT NULL, 
	name_ar VARCHAR(150) NOT NULL, 
	name_en VARCHAR(150), 
	description TEXT, 
	pricing VARCHAR(4) NOT NULL, 
	price FLOAT, 
	category VARCHAR(50) NOT NULL, 
	thumbnail_gradient VARCHAR(500), 
	html_skeleton TEXT, 
	default_content JSON, 
	is_custom BOOLEAN NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	installs INTEGER NOT NULL, 
	rating FLOAT NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_landing_templates_id ON landing_templates (id);
CREATE TABLE landing_pages (
	id INTEGER NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	slug VARCHAR(255) NOT NULL, 
	seo_title_ar VARCHAR(255), 
	seo_title_en VARCHAR(255), 
	seo_desc_ar TEXT, 
	seo_desc_en TEXT, 
	product_id VARCHAR(36), 
	product_name VARCHAR(255), 
	template_id INTEGER, 
	template_name VARCHAR(150), 
	content JSON, 
	status VARCHAR(9) NOT NULL, 
	published_at DATETIME, 
	views_count INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_landing_pages_slug ON landing_pages (slug);
CREATE INDEX ix_landing_pages_id ON landing_pages (id);
CREATE TABLE menu_items (
	id INTEGER NOT NULL, 
	parent_id INTEGER, 
	label_ar VARCHAR(255) NOT NULL, 
	label_en VARCHAR(255), 
	link_type VARCHAR(50) NOT NULL, 
	link_value VARCHAR(500), 
	link_label VARCHAR(255), 
	sort_order INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(parent_id) REFERENCES menu_items (id)
);
CREATE INDEX ix_menu_items_parent_id ON menu_items (parent_id);
CREATE TABLE custom_fields (
	id INTEGER NOT NULL, 
	entity_type VARCHAR(8) NOT NULL, 
	label_ar VARCHAR(200) NOT NULL, 
	label_en VARCHAR(200), 
	field_type VARCHAR(8) NOT NULL, 
	options JSON, 
	sort_order INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, key VARCHAR(50) DEFAULT '', is_required BOOLEAN DEFAULT 0, 
	PRIMARY KEY (id)
);
CREATE TABLE static_pages (
	id INTEGER NOT NULL, 
	title_ar VARCHAR(200) NOT NULL, 
	title_en VARCHAR(200), 
	slug VARCHAR(200) NOT NULL, 
	content_ar TEXT NOT NULL, 
	content_en TEXT, 
	meta_title VARCHAR(200), 
	meta_description VARCHAR(500), 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, views_count INTEGER DEFAULT 0, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_static_pages_slug ON static_pages (slug);
CREATE INDEX ix_static_pages_id ON static_pages (id);
CREATE TABLE custom_field_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            field_id INTEGER,
            entity_id VARCHAR(50),  -- Changed from INTEGER to VARCHAR
            entity_type VARCHAR(50),
            value JSON,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(field_id) REFERENCES custom_fields(id) ON DELETE CASCADE
        );
CREATE INDEX ix_custom_field_values_entity ON custom_field_values (entity_id, entity_type);
CREATE TABLE faqs (
	id INTEGER NOT NULL, 
	question_ar VARCHAR(500) NOT NULL, 
	question_en VARCHAR(500), 
	answer_ar TEXT NOT NULL, 
	answer_en TEXT, 
	sort_order INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	meta_description VARCHAR(500), 
	views_count INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX ix_faqs_id ON faqs (id);
CREATE TABLE payment_gateways (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	slug VARCHAR(50) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	type VARCHAR(7) NOT NULL, 
	config JSON NOT NULL, 
	display_name_ar VARCHAR(100), 
	display_name_en VARCHAR(100), 
	icon_url VARCHAR(500), 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_payment_gateways_slug ON payment_gateways (slug);
CREATE TABLE payment_transactions (
	id INTEGER NOT NULL, 
	order_id INTEGER NOT NULL, 
	customer_id INTEGER, 
	amount FLOAT NOT NULL, 
	currency VARCHAR(10) NOT NULL, 
	status VARCHAR(8) NOT NULL, 
	payment_method VARCHAR(50) NOT NULL, 
	transaction_ref VARCHAR(100), 
	gateway_response JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(order_id) REFERENCES orders (id), 
	FOREIGN KEY(customer_id) REFERENCES customers (id)
);
CREATE INDEX ix_payment_transactions_transaction_ref ON payment_transactions (transaction_ref);
CREATE TABLE shipping_companies (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	slug VARCHAR(50) NOT NULL, 
	logo_url VARCHAR(500), 
	is_active BOOLEAN NOT NULL, 
	tracking_url_template VARCHAR(500), 
	integration_config JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_shipping_companies_slug ON shipping_companies (slug);
CREATE TABLE shipping_zones (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	is_default BOOLEAN NOT NULL, 
	cities JSON NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE shipping_rates (
	id INTEGER NOT NULL, 
	company_id INTEGER NOT NULL, 
	zone_id INTEGER NOT NULL, 
	base_cost FLOAT NOT NULL, 
	per_kg_cost FLOAT NOT NULL, 
	free_shipping_threshold FLOAT, 
	estimated_delivery_days VARCHAR(50), 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(company_id) REFERENCES shipping_companies (id), 
	FOREIGN KEY(zone_id) REFERENCES shipping_zones (id)
);
CREATE TABLE payment_bank_accounts (
	id INTEGER NOT NULL, 
	bank_name VARCHAR(100) NOT NULL, 
	account_name VARCHAR(100) NOT NULL, 
	account_number VARCHAR(50) NOT NULL, 
	iban VARCHAR(50) NOT NULL, 
	swift_code VARCHAR(20), 
	is_active BOOLEAN NOT NULL, 
	show_at_checkout BOOLEAN NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE payment_settings (
	id INTEGER NOT NULL, 
	sms_enabled BOOLEAN NOT NULL, 
	payment_reminder_enabled BOOLEAN NOT NULL, 
	reminder_duration_hours INTEGER NOT NULL, 
	reminder_channel VARCHAR(20) NOT NULL, 
	sms_sender_name VARCHAR(50), 
	owner_name VARCHAR(100), 
	owner_id_number VARCHAR(20), 
	owner_phone VARCHAR(20), 
	owner_email VARCHAR(100), 
	business_name VARCHAR(100), 
	commercial_name VARCHAR(100), 
	business_type VARCHAR(50), 
	business_category VARCHAR(50), 
	cr_number VARCHAR(50), 
	tax_number VARCHAR(50), 
	city VARCHAR(50), 
	expected_volume FLOAT, 
	expected_count INTEGER, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE payment_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link_number VARCHAR(50) UNIQUE,
                order_id INTEGER REFERENCES orders(id),
                customer_name VARCHAR(100),
                customer_mobile VARCHAR(20),
                customer_email VARCHAR(100),
                amount FLOAT NOT NULL,
                currency VARCHAR(10) DEFAULT 'SAR',
                link_status VARCHAR(50) DEFAULT 'active',
                payment_status VARCHAR(50) DEFAULT 'pending',
                expires_at DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
CREATE INDEX idx_payment_links_number ON payment_links(link_number);
CREATE TABLE order_notification_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                status_key VARCHAR(50) NOT NULL,
                channel VARCHAR(20) NOT NULL,
                is_enabled BOOLEAN DEFAULT 0,
                message_text VARCHAR(1000),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
