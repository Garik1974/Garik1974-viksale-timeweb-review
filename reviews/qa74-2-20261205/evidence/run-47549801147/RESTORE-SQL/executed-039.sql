CREATE TABLE `users` (
 `id` int NOT NULL AUTO_INCREMENT,
 `username` varchar(60) COLLATE utf8mb4_unicode_ci NOT NULL,
 `email` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL,
 `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
 `role` enum('admin','editor','user') COLLATE utf8mb4_unicode_ci DEFAULT 'user',
 `is_active` tinyint(1) DEFAULT '1',
 `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
 `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 `phone` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `name` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `avatar` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `city` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
 `is_vip` tinyint(1) DEFAULT '0',
 `status` enum('active','banned','pending') COLLATE utf8mb4_unicode_ci DEFAULT 'active',
 PRIMARY KEY (`id`),
 UNIQUE KEY `username` (`username`),
 UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
