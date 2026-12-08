DROP DATABASE IF EXISTS mangaluru_tourism;
CREATE DATABASE IF NOT EXISTS mangaluru_tourism CHARACTER SET utf8mb4;
USE mangaluru_tourism;

CREATE TABLE IF NOT EXISTS categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS businesses (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(60) NOT NULL,
  category_id INT NOT NULL,
  area VARCHAR(40) NOT NULL,
  price_level TINYINT NOT NULL CHECK (price_level BETWEEN 1 AND 3),
  rating DECIMAL(2,1) NOT NULL DEFAULT 0,
  description VARCHAR(160) NOT NULL,
  phone VARCHAR(20) NOT NULL,
  daily_capacity SMALLINT NOT NULL DEFAULT 6,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (category_id) REFERENCES categories(id)
);

CREATE TABLE IF NOT EXISTS bookings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  reference VARCHAR(12) NOT NULL UNIQUE,
  business_id INT NOT NULL,
  guest_name VARCHAR(60) NOT NULL,
  guest_phone VARCHAR(20) NOT NULL,
  visit_date DATE NOT NULL,
  visit_time TIME NULL,
  guests TINYINT NOT NULL CHECK (guests BETWEEN 1 AND 10),
  notes VARCHAR(160) NULL,
  status ENUM('Confirmed','Cancelled') NOT NULL DEFAULT 'Confirmed',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (business_id) REFERENCES businesses(id),
  INDEX idx_business_date (business_id, visit_date, visit_time)
);

INSERT IGNORE INTO categories (name) VALUES
('Stay'),('Food'),('Guide'),('Activity'),('Craft'),('Transport');

INSERT INTO businesses (name, category_id, area, price_level, rating, description, phone, created_at) VALUES
('Tannirbhavi Seaview Homestay',(SELECT id FROM categories WHERE name='Stay'),'Tannirbhavi',2,4.7,'Four family-run rooms near the beach, with home-cooked Mangalorean breakfast and a rooftop view of the sea.','+91 90000 00001','2026-01-01'),
('Amma’s Coastal Kitchen',(SELECT id FROM categories WHERE name='Food'),'Hampankatta',1,4.8,'Fish curry meals, neer dosa, kori rotti and fresh seafood fry, cooked in a home kitchen.','+91 90000 00002','2026-01-01'),
('Heritage Walk with Ravi',(SELECT id FROM categories WHERE name='Guide'),'Kadri and Bunder',1,4.6,'Two-hour walking tour through old temples, tile-roofed lanes and the Bunder port area.','+91 90000 00003','2026-01-01'),
('Netravati Backwater Boat Rides',(SELECT id FROM categories WHERE name='Activity'),'Netravati river',2,4.5,'Sunrise and sunset boat trips on the backwaters with a local boatman who knows the birds.','+91 90000 00004','2026-01-01'),
('Weaver’s Corner',(SELECT id FROM categories WHERE name='Craft'),'Kudroli',1,4.4,'Handloom sarees and cotton wraps. Watch the loom and buy direct from the weaver.','+91 90000 00005','2026-01-01'),
('Areca Grove Cottages',(SELECT id FROM categories WHERE name='Stay'),'Outskirts of Mangaluru',3,4.9,'Two private cottages among areca and coconut trees, with guided plantation mornings.','+91 90000 00006','2026-01-01'),
('Auto Tours by Salim',(SELECT id FROM categories WHERE name='Transport'),'State Bank bus stand',1,4.3,'Fixed-price day trips by auto-rickshaw to Panambur, Sultan Battery, Pilikula and Ullal.','+91 90000 00007','2026-01-01'),
('Spice Farm Experience',(SELECT id FROM categories WHERE name='Activity'),'Moodbidri road',2,4.6,'Farm walk, spice tasting and a simple lunch on banana leaf.','+91 90000 00008','2026-01-01'),
('Cafe Lighthouse',(SELECT id FROM categories WHERE name='Food'),'Panambur Beach',2,4.2,'Filter coffee, fresh juices and snacks with an ocean view.','+91 90000 00009','2026-01-01'),
('Ocean Pearl',(SELECT id FROM categories WHERE name='Stay'),'PVS',3,4.2,'Multi-cuisine dining with Mangalorean seafood, North Indian and Chinese dishes, plus pure vegetarian South Indian meals.','+91 8352647892','2026-01-01'),
('Mandi Stories',(SELECT id FROM categories WHERE name='Food'),'Central Railway',3,4.3,'Mandi and other Arabian-style rice and meat dishes. Call to ask about the menu and whether they do takeaway.','+91 9264587623','2026-01-01'),
('Pabbas',(SELECT id FROM categories WHERE name='Food'),'MG Road, Lalbagh',1,4,'Famous Mangaluru ice cream parlour known for Gadbad, Pabbas Special and Tiramisu. Dine-in and takeaway.','+91 90000 00010','2026-01-01'),
('The Sea View',(SELECT id FROM categories WHERE name='Food'), 'Ladyhill',3,4.6,'4-star hotel in Ladyhill with two restaurants, rooftop pool, spa and free parking. Close to Mangala Stadium.','+91 8310742560','2026-01-01');

