-- MySQL dump 10.13  Distrib 8.0.46, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: lokesh_papaertrade_bot
-- ------------------------------------------------------
-- Server version	8.0.46

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `admin_users`
--

DROP TABLE IF EXISTS `admin_users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `admin_users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `last_login_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_admin_users_username` (`username`),
  KEY `ix_admin_users_role` (`role`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `admin_users`
--

LOCK TABLES `admin_users` WRITE;
/*!40000 ALTER TABLE `admin_users` DISABLE KEYS */;
INSERT INTO `admin_users` VALUES (1,'admin','scrypt:32768:8:1$OFfxBKiBkvi2k2rr$9c01086a2c711a3f56421d1f92faf60bd3fad16305f5536b73cb9e7c09a2424d345c0608bc2aba7e8be1d16aaa640ed6db2eb618eff4e07e14af82baf0689954','superadmin',1,'2026-12-02 05:21:13','2026-11-23 11:21:33','2026-12-02 05:21:13');
/*!40000 ALTER TABLE `admin_users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `bot_accounts`
--

DROP TABLE IF EXISTS `bot_accounts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `bot_accounts` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `bot_token` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL,
  `bot_username` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `bot_name` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_bot_accounts_bot_token` (`bot_token`),
  KEY `ix_bot_accounts_bot_username` (`bot_username`),
  KEY `ix_bot_accounts_is_active` (`is_active`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `bot_accounts`
--

LOCK TABLES `bot_accounts` WRITE;
/*!40000 ALTER TABLE `bot_accounts` DISABLE KEYS */;
INSERT INTO `bot_accounts` VALUES (1,'Whitextlabelxt','8832653683:AAHmvfOKtRri1kWSPy-tsIn3p_Fo1N-TaOY','extendautbot','Whitextlabelxt',1,'2026-11-23 11:22:37','2026-11-24 07:50:43');
/*!40000 ALTER TABLE `bot_accounts` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `bot_config_settings`
--

DROP TABLE IF EXISTS `bot_config_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `bot_config_settings` (
  `key` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `value` text COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `bot_config_settings`
--

LOCK TABLES `bot_config_settings` WRITE;
/*!40000 ALTER TABLE `bot_config_settings` DISABLE KEYS */;
INSERT INTO `bot_config_settings` VALUES ('admin_telegram_chat_id',''),('support_telegram_username','Fxtripathi'),('telegram_bot_description','🚀 Launch Your Own Branded Trading Platform in Just 1 Hour!\nGet a ready-to-launch trading platform for the Indian Market, Forex & Crypto.\n✅ Your Own Domain & Logo\n✅ Unlimited User IDs\n✅ Custom Theme Options\n✅ Live Option Chain\n✅ Advanced Chart Trading\n✅ Built-in Referral System\n✅ Unlimited Brokers & Sub-Brokers'),('telegram_bot_name','White Label Trading Bot'),('telegram_bot_short_description','Launch your branded trading platform with live demos, unlimited user IDs & 0% revenue share.');
/*!40000 ALTER TABLE `bot_config_settings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `bot_message_logs`
--

DROP TABLE IF EXISTS `bot_message_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `bot_message_logs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `telegram_id` bigint NOT NULL,
  `telegram_message_id` bigint DEFAULT NULL,
  `step_number` int DEFAULT NULL,
  `status` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `error_details` text COLLATE utf8mb4_unicode_ci,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_bot_message_logs_telegram_id` (`telegram_id`),
  KEY `ix_bot_message_logs_status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=53 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `bot_message_logs`
--

LOCK TABLES `bot_message_logs` WRITE;
/*!40000 ALTER TABLE `bot_message_logs` DISABLE KEYS */;
INSERT INTO `bot_message_logs` VALUES (17,1127090143,11,2,'delivered','','2026-11-24 07:59:40'),(18,8314718453,NULL,2,'failed','Retry 1: Telegram API delivery failed','2026-11-24 08:47:21'),(19,8314718453,25,2,'delivered','','2026-11-24 08:51:04'),(20,1127090143,29,2,'delivered','','2026-11-24 08:53:19'),(21,8314718453,32,2,'delivered','','2026-11-24 08:55:57'),(22,1749062086,35,2,'delivered','','2026-11-24 12:21:49'),(23,1186576259,47,2,'delivered','','2026-11-24 18:48:00'),(24,7823936134,50,2,'delivered','','2026-11-24 18:50:52'),(25,935273618,53,2,'delivered','','2026-11-25 05:01:26'),(26,6497485444,56,2,'delivered','','2026-11-25 06:26:59'),(27,7906406494,59,2,'delivered','','2026-11-25 07:14:35'),(28,8441625988,63,2,'delivered','','2026-11-25 07:21:15'),(29,2007037296,83,2,'delivered','','2026-11-25 09:43:20'),(30,6819468363,93,2,'delivered','','2026-11-25 10:47:58'),(31,8689299246,104,2,'delivered','','2026-11-25 18:57:31'),(32,8721922494,154,2,'delivered','','2026-11-26 12:20:18'),(33,5549350998,161,2,'delivered','','2026-11-26 17:29:06'),(34,8750329022,164,2,'delivered','','2026-11-26 19:13:49'),(35,6891062213,167,2,'delivered','','2026-11-26 19:29:40'),(36,6271630015,174,2,'delivered','','2026-11-27 03:17:40'),(37,5819420317,258,2,'delivered','','2026-11-27 12:48:30'),(38,8603243016,261,2,'delivered','','2026-11-27 14:37:31'),(39,7955097193,267,2,'delivered','','2026-11-28 09:35:13'),(40,1543377974,273,2,'delivered','','2026-11-28 19:15:36'),(41,6851367302,285,2,'delivered','','2026-11-30 08:11:55'),(42,5868966689,323,2,'delivered','','2026-12-02 05:19:36'),(43,6144494991,324,2,'delivered','','2026-12-02 05:19:38'),(44,1079226574,325,2,'delivered','','2026-12-02 05:19:39'),(45,5372868481,326,2,'delivered','','2026-12-02 05:19:39'),(46,1283835907,327,2,'delivered','','2026-12-02 05:19:39'),(47,5483609967,328,2,'delivered','','2026-12-02 05:19:40'),(48,916229530,329,2,'delivered','','2026-12-02 05:19:42'),(49,979485185,330,2,'delivered','','2026-12-02 05:19:43'),(50,173588740,331,2,'delivered','','2026-12-02 05:19:43'),(51,7344829599,332,2,'delivered','','2026-12-02 05:19:43'),(52,1935858461,333,2,'delivered','','2026-12-02 05:19:44');
/*!40000 ALTER TABLE `bot_message_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `bot_settings`
--

DROP TABLE IF EXISTS `bot_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `bot_settings` (
  `key` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `value` text COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `bot_settings`
--

LOCK TABLES `bot_settings` WRITE;
/*!40000 ALTER TABLE `bot_settings` DISABLE KEYS */;
INSERT INTO `bot_settings` VALUES ('bot_commands','[{\"command\": \"start\", \"description\": \"Welcome & show menu\", \"action\": \"start\", \"value\": \"\", \"enabled\": true}, {\"command\": \"chat\", \"description\": \"Start 1-on-1 private chat with support\", \"action\": \"chat\", \"value\": \"\", \"enabled\": true}]'),('bot_name','User Information Bot'),('bot_username',''),('messages','{\"welcome\": \"Welcome to <b>User Information Bot</b>! \\ud83d\\udc4b\\n\\nHello, <b>{first_name}</b>! Please select what you\'d like to do using the buttons below:\", \"welcome_image\": \"\", \"help\": \"\\u2753 <b>User Information Bot Help:</b>\\n\\n\\u2022 <b>\\ud83d\\udc64 My Profile:</b> View your captured Telegram record.\\n\\u2022 <b>\\ud83d\\udcac 1-on-1 Chat:</b> Open a direct private 1-on-1 chat with support.\\n\\nTap any button below to get started.\", \"chat_prompt\": \"\\ud83d\\udcac <b>Start 1-on-1 Chat</b>\\n\\nTap the button below to start a private 1-on-1 chat directly with <b>@support</b>:\"}'),('questions','{}'),('support_username','support');
/*!40000 ALTER TABLE `bot_settings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `bot_users`
--

DROP TABLE IF EXISTS `bot_users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `bot_users` (
  `telegram_id` bigint NOT NULL AUTO_INCREMENT,
  `chat_id` bigint NOT NULL,
  `username` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `first_name` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL,
  `last_name` varchar(256) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `lead_status` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `notes` text COLLATE utf8mb4_unicode_ci,
  `is_opted_out` tinyint(1) NOT NULL,
  `start_time` datetime NOT NULL,
  `last_active_at` datetime NOT NULL,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  PRIMARY KEY (`telegram_id`),
  KEY `ix_bot_users_chat_id` (`chat_id`),
  KEY `ix_bot_users_username` (`username`),
  KEY `ix_bot_users_lead_status` (`lead_status`)
) ENGINE=InnoDB AUTO_INCREMENT=8892312744 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `bot_users`
--

LOCK TABLES `bot_users` WRITE;
/*!40000 ALTER TABLE `bot_users` DISABLE KEYS */;
INSERT INTO `bot_users` VALUES (173588740,173588740,'kbodani','kaushal','bodani','new','',0,'2026-12-02 05:17:38','2026-12-02 05:17:38','2026-12-02 05:17:38','2026-12-02 05:17:38'),(916229530,916229530,'Santoshrocky','SantoshRocky',NULL,'new','',0,'2026-12-02 05:17:38','2026-12-02 05:17:38','2026-12-02 05:17:38','2026-12-02 05:17:38'),(935273618,935273618,NULL,'Akshay','Tandel','new','',0,'2026-11-25 04:59:24','2026-11-25 10:37:40','2026-11-25 04:59:24','2026-11-25 10:37:40'),(979485185,979485185,'besttradingtools12','Best trading','Tools','new','',0,'2026-12-02 05:17:38','2026-12-02 05:17:38','2026-12-02 05:17:38','2026-12-02 05:17:38'),(1062701325,1062701325,'TejyaD','Tejya',NULL,'new','',0,'2026-11-26 05:24:59','2026-11-26 05:25:09','2026-11-26 05:24:59','2026-11-26 05:25:09'),(1079226574,1079226574,'skyomgg','ABHI','Junction','new','',0,'2026-12-02 05:17:36','2026-12-02 05:17:36','2026-12-02 05:17:36','2026-12-02 05:17:36'),(1127090143,1127090143,'Loki2714','Lokesh','Patel','new','',0,'2026-11-24 07:56:20','2026-11-26 12:44:34','2026-11-24 07:56:20','2026-11-26 12:44:34'),(1159489334,1159489334,NULL,'adj',NULL,'new','',0,'2026-11-24 18:46:05','2026-11-25 10:37:47','2026-11-24 18:46:05','2026-11-25 10:37:47'),(1186576259,1186576259,'joshi11111','Joshi',NULL,'new','',0,'2026-11-24 18:45:59','2026-11-25 10:37:53','2026-11-24 18:45:59','2026-11-25 10:37:53'),(1198656229,1198656229,NULL,'Suraj','Publication','new','',0,'2026-11-24 18:15:31','2026-11-25 10:37:58','2026-11-24 18:15:31','2026-11-25 10:37:58'),(1283835907,1283835907,'BharatGoldSignals7','BharatGoldSignals',NULL,'new','',0,'2026-12-02 05:17:37','2026-12-02 05:17:37','2026-12-02 05:17:37','2026-12-02 05:17:37'),(1468419410,1468419410,'Adarshhhh28','Adarsh','Kaushal','opted_out','',1,'2026-11-24 08:44:58','2026-11-25 07:25:30','2026-11-24 08:44:58','2026-11-25 07:25:30'),(1522051737,1522051737,'Jjjfhvb','Gfgg',NULL,'new','',0,'2026-11-25 15:59:41','2026-11-25 16:00:00','2026-11-25 15:59:41','2026-11-25 16:00:00'),(1543377974,1543377974,'vikram_rj13','彡[ᴠɪᴋʀᴀᴍ.ʀᴊ13]彡',NULL,'new','',0,'2026-11-28 19:13:35','2026-11-28 19:13:35','2026-11-28 19:13:35','2026-11-28 19:13:35'),(1620536624,1620536624,'irshad2100','Irshad','Mansuri','new','',0,'2026-11-28 16:20:06','2026-11-28 16:20:11','2026-11-28 16:20:06','2026-11-28 16:20:11'),(1749062086,1749062086,'EXPERT_ELT','Expert -','ELT™','new','',0,'2026-11-24 12:19:47','2026-11-24 12:19:47','2026-11-24 12:19:47','2026-11-24 12:19:47'),(1935858461,1935858461,'Soldier_on_chart','Soldier on','Chart','new','',0,'2026-12-02 05:17:39','2026-12-02 05:17:39','2026-12-02 05:17:39','2026-12-02 05:17:39'),(2007037296,2007037296,NULL,'Deepak Kumar',NULL,'new','',0,'2026-11-25 09:41:18','2026-11-25 10:35:34','2026-11-25 09:41:18','2026-11-25 10:35:34'),(5372868481,5372868481,NULL,'kodag','Amol Sk','new','',0,'2026-12-02 05:17:36','2026-12-02 05:17:36','2026-12-02 05:17:36','2026-12-02 05:17:36'),(5483609967,5483609967,'Vikrm06','Vikrm',NULL,'new','',0,'2026-12-02 05:17:37','2026-12-02 05:17:37','2026-12-02 05:17:37','2026-12-02 05:17:37'),(5549350998,5549350998,'zoom_clf','K','K','new','',0,'2026-11-26 17:27:02','2026-11-26 17:27:02','2026-11-26 17:27:02','2026-11-26 17:27:02'),(5582984464,5582984464,NULL,'Vin',NULL,'new','',0,'2026-11-27 02:50:03','2026-11-27 02:50:56','2026-11-27 02:50:03','2026-11-27 02:50:56'),(5819420317,5819420317,'ItMrcool','Mr cool',NULL,'new','',0,'2026-11-27 12:46:29','2026-11-27 12:46:29','2026-11-27 12:46:29','2026-11-27 12:46:29'),(5868966689,5868966689,'ChartistShashi','Chartist','Shashi','new','',0,'2026-12-02 05:17:35','2026-12-02 05:17:35','2026-12-02 05:17:35','2026-12-02 05:17:35'),(5949647225,5949647225,'Collegegaya','College',NULL,'new','',0,'2026-11-26 05:01:08','2026-11-26 05:01:37','2026-11-26 05:01:08','2026-11-26 05:01:37'),(6003716756,6003716756,'nthg456','Nthg',NULL,'new','',0,'2026-11-26 10:40:34','2026-11-26 10:40:39','2026-11-26 10:40:34','2026-11-26 10:40:39'),(6144494991,6144494991,'Sg_Sir','Dr. Supratim','Ghosh','new','',0,'2026-12-02 05:17:35','2026-12-02 05:17:35','2026-12-02 05:17:35','2026-12-02 05:17:35'),(6271630015,6271630015,NULL,'Siddhant','YT','new','',0,'2026-11-27 03:15:39','2026-11-27 03:15:39','2026-11-27 03:15:39','2026-11-27 03:15:39'),(6497485444,6497485444,NULL,'Suraj','Kushwaha','new','',0,'2026-11-25 06:24:41','2026-11-25 06:24:41','2026-11-25 06:24:41','2026-11-25 06:24:41'),(6663913056,6663913056,'Avd7099','AAA',NULL,'new','',0,'2026-11-30 08:07:26','2026-11-30 08:08:11','2026-11-30 08:07:26','2026-11-30 08:08:11'),(6819468363,6819468363,NULL,'Ss',NULL,'new','',0,'2026-11-25 10:45:56','2026-11-25 10:45:56','2026-11-25 10:45:56','2026-11-25 10:45:56'),(6851367302,6851367302,'Saad5416','Max',NULL,'new','',0,'2026-11-30 08:09:54','2026-11-30 08:09:54','2026-11-30 08:09:54','2026-11-30 08:09:54'),(6891062213,6891062213,NULL,'Vikash Kumar Saxena',NULL,'new','',0,'2026-11-26 19:27:38','2026-11-26 19:30:12','2026-11-26 19:27:38','2026-11-26 19:30:12'),(6966014733,6966014733,'x_alex01','ALEX',NULL,'new','',0,'2026-11-30 04:37:07','2026-11-30 04:37:28','2026-11-30 04:37:07','2026-11-30 04:37:28'),(7208587852,7208587852,'RajSoftware8','Software & Scanner','Raj','new','',0,'2026-11-30 05:48:01','2026-11-30 05:49:40','2026-11-30 05:48:01','2026-11-30 05:49:40'),(7344829599,7344829599,'Ashokgurustockmarket','ASHOK GURU','STOCK MARKET','new','',0,'2026-12-02 05:17:39','2026-12-02 05:17:39','2026-12-02 05:17:39','2026-12-02 05:17:39'),(7560221624,7560221624,'ujjalsk8509','Ujjal','Sk','new','',0,'2026-11-24 16:08:49','2026-11-24 16:09:07','2026-11-24 16:08:49','2026-11-24 16:09:07'),(7823936134,7823936134,NULL,'Sypiso',NULL,'new','',0,'2026-11-24 18:48:49','2026-11-25 10:37:44','2026-11-24 18:48:49','2026-11-25 10:37:44'),(7896148778,7896148778,'PANKAJTDBULLL','pankajnandi','WHAT APP BACKUP USA','new','',0,'2026-11-27 16:32:26','2026-11-27 16:32:39','2026-11-27 16:32:26','2026-11-27 16:32:39'),(7906406494,7906406494,NULL,'Shubh','Jaiswal','new','',0,'2026-11-25 07:12:33','2026-11-25 07:12:33','2026-11-25 07:12:33','2026-11-25 07:12:33'),(7955097193,7955097193,NULL,'Manindra','Saini','new','',0,'2026-11-28 09:33:12','2026-11-28 09:33:12','2026-11-28 09:33:12','2026-11-28 09:33:12'),(8314718453,8314718453,'neerajkudewangan','Neeraj','Dewangan','new','',0,'2026-11-24 08:36:55','2026-11-24 08:53:57','2026-11-24 08:36:55','2026-11-24 08:53:57'),(8441625988,8441625988,NULL,'Trading',NULL,'new','',0,'2026-11-25 07:19:12','2026-11-25 10:37:33','2026-11-25 07:19:12','2026-11-25 10:37:33'),(8603243016,8603243016,NULL,'PANKAJKUMAR','NAYI','new','',0,'2026-11-27 14:35:28','2026-11-27 14:35:28','2026-11-27 14:35:28','2026-11-27 14:35:28'),(8642552326,8642552326,'FALCONFX09','FALCON 🏴',NULL,'new','',0,'2026-11-25 14:49:15','2026-11-25 14:49:40','2026-11-25 14:49:15','2026-11-25 14:49:40'),(8676326809,8676326809,'Fxtripathi','Tripathi','Ji','new','',0,'2026-11-24 08:05:18','2026-11-25 07:46:08','2026-11-24 08:05:18','2026-11-25 07:46:08'),(8689299246,8689299246,'TraderSameer1','Sameer',NULL,'new','',0,'2026-11-25 18:55:28','2026-11-25 18:55:29','2026-11-25 18:55:28','2026-11-25 18:55:29'),(8721922494,8721922494,NULL,'Tiwari',NULL,'new','',0,'2026-11-26 12:18:00','2026-11-26 12:18:00','2026-11-26 12:18:00','2026-11-26 12:18:00'),(8750329022,8750329022,'Arav_singh_ji','ARAV','Singh','new','',0,'2026-11-26 19:11:48','2026-11-26 19:11:48','2026-11-26 19:11:48','2026-11-26 19:11:48'),(8892312743,8892312743,NULL,'Bittronexa',NULL,'new','',0,'2026-11-26 16:10:02','2026-11-26 16:10:54','2026-11-26 16:10:02','2026-11-26 16:10:54');
/*!40000 ALTER TABLE `bot_users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `campaign_messages`
--

DROP TABLE IF EXISTS `campaign_messages`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `campaign_messages` (
  `id` int NOT NULL AUTO_INCREMENT,
  `step_number` int NOT NULL,
  `title` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `delay_minutes` int NOT NULL,
  `delay_seconds` int NOT NULL,
  `message_text` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `media_type` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `media_urls` text COLLATE utf8mb4_unicode_ci,
  `is_active` tinyint(1) NOT NULL,
  `sort_order` int NOT NULL,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_campaign_messages_step_number` (`step_number`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `campaign_messages`
--

LOCK TABLES `campaign_messages` WRITE;
/*!40000 ALTER TABLE `campaign_messages` DISABLE KEYS */;
INSERT INTO `campaign_messages` VALUES (11,1,'Message 1 — White Label Platforms Overview (Immediate)',0,0,'🚀 <b>Welcome to Your White Label Trading Platform!</b>\n\nLaunch your own branded trading business with a ready-to-use platform.\nChoose the platform that best fits your business. Both options include <b>UNLIMITED IDs with ZERO per-ID charges</b>.\n\n━━━━━━━━━━━━━━\n🔹 <b>PLATFORM 01 — Trading UI</b>\n🔗 <b>User Panel Demo:</b> https://demo2-d.netlify.app\n🔐 <b>Admin Panel:</b> https://admin2.profitmaxx.co.in/login\n👤 <b>Login ID:</b> <code>ADM001</code>\n🔑 <b>Password:</b> <code>11223355</code>\n\n━━━━━━━━━━━━━━\n🔹 <b>PLATFORM 02 — Advanced Trading UI</b>\n🔗 <b>Live Demo:</b> https://demo.profitmaxx.co.in/market\n🔐 <b>Admin Panel:</b> https://admin2.profitmaxx.co.in/login\n👤 <b>Login ID:</b> <code>ADM001</code>\n🔑 <b>Password:</b> <code>11223355</code>\n\n━━━━━━━━━━━━━━\n✨ <b>Platform Highlights</b>\n✅ Your Own Brand, Logo & Domain\n✅ Professional Trading Interface\n✅ Unlimited User IDs\n✅ No Per-ID Charges\n✅ Modern & Smooth Trading Experience\n✅ Dedicated Admin Panel\n\n💼 <i>Your Brand. Your Platform. Your Business.</i>\n📞 <b>Interested?</b> Contact us for pricing, setup details or a personal live walkthrough.','none','',1,1,'2026-11-24 07:55:13','2026-11-24 07:55:13'),(12,2,'Message 2 — Affordable Pricing Plans (After 2 minutes)',2,0,'💰 <b>Affordable Pricing Plans</b>\n\nChoose the plan that works best for your business:\n\n🔹 <b>Monthly Plan</b>\n₹35,000 / Month\n\n🔹 <b>One-Time Plan</b>\n₹1,00,000 for 9 Months\n\n🏢 <b>Hosted on Your Own Server</b>\n\n🚀 <b>Want to get started or have questions about pricing and setup?</b>\n📩 Contact us for enquiries, details and a personal walkthrough: @{support_username}','none','',1,2,'2026-11-24 07:55:13','2026-11-24 07:55:13');
/*!40000 ALTER TABLE `campaign_messages` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `followup_jobs`
--

DROP TABLE IF EXISTS `followup_jobs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `followup_jobs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `telegram_id` bigint NOT NULL,
  `step_number` int NOT NULL,
  `message_id` int DEFAULT NULL,
  `scheduled_at` datetime NOT NULL,
  `status` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `sent_at` datetime DEFAULT NULL,
  `retry_count` int NOT NULL,
  `error_details` text COLLATE utf8mb4_unicode_ci,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `message_id` (`message_id`),
  KEY `ix_followup_jobs_scheduled_at` (`scheduled_at`),
  KEY `ix_followup_jobs_step_number` (`step_number`),
  KEY `ix_followup_jobs_telegram_id` (`telegram_id`),
  KEY `ix_followup_jobs_status` (`status`),
  CONSTRAINT `followup_jobs_ibfk_1` FOREIGN KEY (`telegram_id`) REFERENCES `bot_users` (`telegram_id`) ON DELETE CASCADE,
  CONSTRAINT `followup_jobs_ibfk_2` FOREIGN KEY (`message_id`) REFERENCES `campaign_messages` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB AUTO_INCREMENT=88 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `followup_jobs`
--

LOCK TABLES `followup_jobs` WRITE;
/*!40000 ALTER TABLE `followup_jobs` DISABLE KEYS */;
INSERT INTO `followup_jobs` VALUES (31,1127090143,2,12,'2026-11-24 07:58:20','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-24 07:56:20','2026-11-24 07:56:22'),(32,1127090143,2,12,'2026-11-24 07:59:38','sent','2026-11-24 07:59:40',0,NULL,'2026-11-24 07:57:38','2026-11-24 07:59:40'),(33,8676326809,2,12,'2026-11-24 08:07:18','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-24 08:05:18','2026-11-24 08:05:23'),(34,8314718453,2,12,'2026-11-24 08:38:56','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-24 08:36:56','2026-11-24 08:37:02'),(35,1468419410,2,12,'2026-11-24 08:46:59','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-24 08:44:59','2026-11-24 08:45:42'),(36,8314718453,2,12,'2026-11-24 08:49:21','cancelled',NULL,1,'Cancelled: rescheduled_on_start','2026-11-24 08:45:19','2026-11-24 08:49:03'),(37,8314718453,2,12,'2026-11-24 08:51:03','sent','2026-11-24 08:51:04',0,NULL,'2026-11-24 08:49:03','2026-11-24 08:51:04'),(38,1127090143,2,12,'2026-11-24 08:53:18','sent','2026-11-24 08:53:19',0,NULL,'2026-11-24 08:51:18','2026-11-24 08:53:19'),(39,8314718453,2,12,'2026-11-24 08:55:55','sent','2026-11-24 08:55:57',0,NULL,'2026-11-24 08:53:55','2026-11-24 08:55:57'),(40,1749062086,2,12,'2026-11-24 12:21:47','sent','2026-11-24 12:21:49',0,NULL,'2026-11-24 12:19:47','2026-11-24 12:21:49'),(41,7560221624,2,12,'2026-11-24 16:10:49','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-24 16:08:49','2026-11-24 16:09:07'),(42,1198656229,2,12,'2026-11-24 18:17:32','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-24 18:15:32','2026-11-24 18:15:57'),(43,1186576259,2,12,'2026-11-24 18:47:59','sent','2026-11-24 18:48:00',0,NULL,'2026-11-24 18:45:59','2026-11-24 18:48:00'),(44,1159489334,2,12,'2026-11-24 18:48:06','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-24 18:46:06','2026-11-24 18:46:37'),(45,7823936134,2,12,'2026-11-24 18:50:50','sent','2026-11-24 18:50:52',0,NULL,'2026-11-24 18:48:50','2026-11-24 18:50:52'),(46,935273618,2,12,'2026-11-25 05:01:24','sent','2026-11-25 05:01:26',0,NULL,'2026-11-25 04:59:24','2026-11-25 05:01:26'),(47,6497485444,2,12,'2026-11-25 06:26:42','sent','2026-11-25 06:26:59',0,NULL,'2026-11-25 06:24:42','2026-11-25 06:26:59'),(48,7906406494,2,12,'2026-11-25 07:14:33','sent','2026-11-25 07:14:35',0,NULL,'2026-11-25 07:12:33','2026-11-25 07:14:35'),(49,8441625988,2,12,'2026-11-25 07:21:13','sent','2026-11-25 07:21:15',0,NULL,'2026-11-25 07:19:13','2026-11-25 07:21:15'),(50,1468419410,2,12,'2026-11-25 07:26:15','cancelled',NULL,0,'Cancelled: user_opted_out','2026-11-25 07:24:15','2026-11-25 07:24:18'),(51,2007037296,2,12,'2026-11-25 09:43:19','sent','2026-11-25 09:43:20',0,NULL,'2026-11-25 09:41:19','2026-11-25 09:43:20'),(52,6819468363,2,12,'2026-11-25 10:47:57','sent','2026-11-25 10:47:58',0,NULL,'2026-11-25 10:45:57','2026-11-25 10:47:58'),(53,8642552326,2,12,'2026-11-25 14:51:16','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-25 14:49:16','2026-11-25 14:49:40'),(54,1522051737,2,12,'2026-11-25 16:01:42','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-25 15:59:42','2026-11-25 16:00:00'),(55,8689299246,2,12,'2026-11-25 18:57:28','cancelled',NULL,0,'Cancelled: rescheduled_on_start','2026-11-25 18:55:28','2026-11-25 18:55:29'),(56,8689299246,2,12,'2026-11-25 18:57:29','sent','2026-11-25 18:57:31',0,NULL,'2026-11-25 18:55:29','2026-11-25 18:57:31'),(57,5949647225,2,12,'2026-11-26 05:03:09','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-26 05:01:09','2026-11-26 05:01:37'),(58,1062701325,2,12,'2026-11-26 05:26:59','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-26 05:24:59','2026-11-26 05:25:09'),(59,6003716756,2,12,'2026-11-26 10:42:35','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-26 10:40:35','2026-11-26 10:40:39'),(60,8721922494,2,12,'2026-11-26 12:20:01','sent','2026-11-26 12:20:18',0,NULL,'2026-11-26 12:18:01','2026-11-26 12:20:18'),(61,8892312743,2,12,'2026-11-26 16:12:02','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-26 16:10:02','2026-11-26 16:10:54'),(62,5549350998,2,12,'2026-11-26 17:29:03','sent','2026-11-26 17:29:06',0,NULL,'2026-11-26 17:27:03','2026-11-26 17:29:06'),(63,8750329022,2,12,'2026-11-26 19:13:48','sent','2026-11-26 19:13:49',0,NULL,'2026-11-26 19:11:48','2026-11-26 19:13:49'),(64,6891062213,2,12,'2026-11-26 19:29:39','sent','2026-11-26 19:29:40',0,NULL,'2026-11-26 19:27:39','2026-11-26 19:29:40'),(65,5582984464,2,12,'2026-11-27 02:52:04','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-27 02:50:04','2026-11-27 02:50:56'),(66,6271630015,2,12,'2026-11-27 03:17:39','sent','2026-11-27 03:17:40',0,NULL,'2026-11-27 03:15:39','2026-11-27 03:17:40'),(67,5819420317,2,12,'2026-11-27 12:48:29','sent','2026-11-27 12:48:30',0,NULL,'2026-11-27 12:46:29','2026-11-27 12:48:30'),(68,8603243016,2,12,'2026-11-27 14:37:29','sent','2026-11-27 14:37:31',0,NULL,'2026-11-27 14:35:29','2026-11-27 14:37:31'),(69,7896148778,2,12,'2026-11-27 16:34:26','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-27 16:32:26','2026-11-27 16:32:39'),(70,7955097193,2,12,'2026-11-28 09:35:12','sent','2026-11-28 09:35:13',0,NULL,'2026-11-28 09:33:12','2026-11-28 09:35:13'),(71,1620536624,2,12,'2026-11-28 16:22:06','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-28 16:20:06','2026-11-28 16:20:11'),(72,1543377974,2,12,'2026-11-28 19:15:35','sent','2026-11-28 19:15:36',0,NULL,'2026-11-28 19:13:35','2026-11-28 19:15:36'),(73,6966014733,2,12,'2026-11-30 04:39:07','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-30 04:37:07','2026-11-30 04:37:28'),(74,7208587852,2,12,'2026-11-30 05:50:01','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-30 05:48:01','2026-11-30 05:49:40'),(75,6663913056,2,12,'2026-11-30 08:09:27','cancelled',NULL,0,'Cancelled: pricing_already_viewed','2026-11-30 08:07:27','2026-11-30 08:08:11'),(76,6851367302,2,12,'2026-11-30 08:11:54','sent','2026-11-30 08:11:55',0,NULL,'2026-11-30 08:09:54','2026-11-30 08:11:55'),(77,5868966689,2,12,'2026-12-02 05:19:35','sent','2026-12-02 05:19:36',0,NULL,'2026-12-02 05:17:35','2026-12-02 05:19:36'),(78,6144494991,2,12,'2026-12-02 05:19:36','sent','2026-12-02 05:19:38',0,NULL,'2026-12-02 05:17:36','2026-12-02 05:19:38'),(79,1079226574,2,12,'2026-12-02 05:19:36','sent','2026-12-02 05:19:39',0,NULL,'2026-12-02 05:17:36','2026-12-02 05:19:39'),(80,5372868481,2,12,'2026-12-02 05:19:37','sent','2026-12-02 05:19:39',0,NULL,'2026-12-02 05:17:37','2026-12-02 05:19:39'),(81,1283835907,2,12,'2026-12-02 05:19:37','sent','2026-12-02 05:19:39',0,NULL,'2026-12-02 05:17:37','2026-12-02 05:19:39'),(82,5483609967,2,12,'2026-12-02 05:19:37','sent','2026-12-02 05:19:40',0,NULL,'2026-12-02 05:17:37','2026-12-02 05:19:40'),(83,916229530,2,12,'2026-12-02 05:19:38','sent','2026-12-02 05:19:42',0,NULL,'2026-12-02 05:17:38','2026-12-02 05:19:42'),(84,979485185,2,12,'2026-12-02 05:19:38','sent','2026-12-02 05:19:43',0,NULL,'2026-12-02 05:17:38','2026-12-02 05:19:43'),(85,173588740,2,12,'2026-12-02 05:19:39','sent','2026-12-02 05:19:43',0,NULL,'2026-12-02 05:17:39','2026-12-02 05:19:43'),(86,7344829599,2,12,'2026-12-02 05:19:39','sent','2026-12-02 05:19:43',0,NULL,'2026-12-02 05:17:39','2026-12-02 05:19:43'),(87,1935858461,2,12,'2026-12-02 05:19:40','sent','2026-12-02 05:19:44',0,NULL,'2026-12-02 05:17:40','2026-12-02 05:19:44');
/*!40000 ALTER TABLE `followup_jobs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `menu_buttons`
--

DROP TABLE IF EXISTS `menu_buttons`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `menu_buttons` (
  `id` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `text` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `type` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `value` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `row` int NOT NULL,
  `enabled` tinyint(1) NOT NULL,
  `sort_order` int NOT NULL,
  `image_url` text COLLATE utf8mb4_unicode_ci,
  `parent_id` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `url` text COLLATE utf8mb4_unicode_ci,
  `is_single_use` tinyint(1) DEFAULT '0',
  `placement` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT 'bottom_keyboard',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `menu_buttons`
--

LOCK TABLES `menu_buttons` WRITE;
/*!40000 ALTER TABLE `menu_buttons` DISABLE KEYS */;
INSERT INTO `menu_buttons` VALUES ('btn_contact','📞 Connect With Team','url','📞 <b>Connect With Team & Personal Walkthrough:</b>\n\nInterested in launching your own branded platform or have questions about setup?\n\n👉 Chat directly with our support team: @{support_username}\n🔗 Direct link: https://t.me/{support_username}?text=Hi%2C%20I%27ve%20gone%20through%20the%20demos%20and%20pricing%2C%20and%20I%27m%20quite%20interested%20in%20the%20platform.%20I%27d%20like%20to%20know%20how%20to%20get%20started.%20Could%20you%20guide%20me%20through%20the%20next%20steps%3F',1,1,2,'',NULL,'https://t.me/{support_username}?text=Hi%2C%20I%27ve%20gone%20through%20the%20demos%20and%20pricing%2C%20and%20I%27m%20quite%20interested%20in%20the%20platform.%20I%27d%20like%20to%20know%20how%20to%20get%20started.%20Could%20you%20guide%20me%20through%20the%20next%20steps%3F',0,'inline_message'),('btn_pricing','💰 Pricing Plans','reply_text','💰 <b>Affordable Pricing Plans</b>\n\nChoose the plan that works best for your business:\n\n🔹 <b>Monthly Plan</b>\n₹35,000 / Month\n\n🔹 <b>One-Time Plan</b>\n₹1,00,000 for 9 Months\n\n🏢 <b>Hosted on Your Own Server</b>\n\n🚀 <b>Want to get started or have questions about pricing and setup?</b>\n📩 Contact us for enquiries, details and a personal walkthrough: @{support_username}',0,1,1,'',NULL,'',1,'inline_message');
/*!40000 ALTER TABLE `menu_buttons` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `processed_updates`
--

DROP TABLE IF EXISTS `processed_updates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `processed_updates` (
  `update_id` bigint NOT NULL AUTO_INCREMENT,
  `processed_at` datetime NOT NULL,
  PRIMARY KEY (`update_id`)
) ENGINE=InnoDB AUTO_INCREMENT=747994374 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `processed_updates`
--

LOCK TABLES `processed_updates` WRITE;
/*!40000 ALTER TABLE `processed_updates` DISABLE KEYS */;
INSERT INTO `processed_updates` VALUES (140826137,'2026-11-23 11:22:38'),(140826139,'2026-11-23 11:25:24'),(140826140,'2026-11-23 11:25:44'),(140826141,'2026-11-23 11:28:19'),(140826142,'2026-11-23 11:30:52'),(140826143,'2026-11-23 11:31:20'),(140826144,'2026-11-23 11:31:24'),(140826145,'2026-11-23 11:32:08'),(140826146,'2026-11-23 11:32:23'),(140826147,'2026-11-23 11:32:50'),(140826148,'2026-11-23 11:32:54'),(140826149,'2026-11-23 11:33:02'),(140826150,'2026-11-23 11:33:25'),(140826151,'2026-11-23 11:33:25'),(140826152,'2026-11-23 11:33:30'),(140826153,'2026-11-23 11:33:33'),(140826154,'2026-11-23 11:34:34'),(140826155,'2026-11-23 11:34:36'),(140826156,'2026-11-23 11:36:07'),(140826157,'2026-11-23 11:40:02'),(140826158,'2026-11-23 11:40:51'),(140826159,'2026-11-23 11:41:42'),(140826160,'2026-11-23 11:42:31'),(140826161,'2026-11-23 11:42:46'),(140826162,'2026-11-23 11:54:08'),(140826163,'2026-11-23 11:54:25'),(140826164,'2026-11-23 11:54:28'),(140826165,'2026-11-23 11:54:31'),(140826166,'2026-11-23 11:57:24'),(140826167,'2026-11-23 11:57:28'),(140826168,'2026-11-23 11:58:15'),(140826169,'2026-11-23 11:58:19'),(140826170,'2026-11-23 11:58:33'),(140826171,'2026-11-23 12:05:46'),(140826172,'2026-11-23 12:05:50'),(140826173,'2026-11-23 12:05:56'),(140826174,'2026-11-23 12:06:04'),(140826175,'2026-11-23 12:06:07'),(140826176,'2026-11-23 12:06:08'),(140826177,'2026-11-23 12:06:17'),(140826178,'2026-11-23 12:06:24'),(140826179,'2026-11-23 12:06:28'),(140826180,'2026-11-23 12:06:29'),(140826181,'2026-11-23 12:06:36'),(140826182,'2026-11-23 12:09:28'),(140826183,'2026-11-23 12:09:31'),(140826184,'2026-11-23 12:09:36'),(140826185,'2026-11-23 12:09:37'),(140826186,'2026-11-23 12:09:39'),(140826187,'2026-11-23 12:09:52'),(140826188,'2026-11-23 12:12:23'),(140826189,'2026-11-23 12:12:25'),(140826190,'2026-11-23 12:12:43'),(140826191,'2026-11-23 12:12:45'),(140826192,'2026-11-23 12:12:45'),(140826193,'2026-11-23 12:12:47'),(140826194,'2026-11-23 12:12:51'),(140826195,'2026-11-23 12:12:52'),(140826196,'2026-11-23 12:12:52'),(140826197,'2026-11-23 12:12:53'),(140826198,'2026-11-23 12:12:53'),(140826199,'2026-11-23 12:12:56'),(140826200,'2026-11-23 12:12:58'),(140826201,'2026-11-23 12:12:59'),(140826202,'2026-11-23 12:26:08'),(140826203,'2026-11-23 12:26:32'),(140826204,'2026-11-23 12:26:37'),(140826205,'2026-11-23 12:26:39'),(140826206,'2026-11-23 12:26:41'),(140826207,'2026-11-23 12:26:43'),(140826208,'2026-11-23 12:37:25'),(140826209,'2026-11-23 12:37:44'),(140826210,'2026-11-23 12:43:58'),(140826211,'2026-11-23 12:44:14'),(140826212,'2026-11-23 12:44:43'),(140826213,'2026-11-23 12:44:45'),(140826214,'2026-11-23 12:44:46'),(140826215,'2026-11-23 12:44:47'),(140826216,'2026-11-23 12:44:47'),(140826217,'2026-11-23 12:44:47'),(140826218,'2026-11-23 12:44:47'),(140826219,'2026-11-23 12:44:48'),(140826220,'2026-11-23 12:44:48'),(140826221,'2026-11-23 12:44:48'),(140826222,'2026-11-23 12:45:06'),(140826223,'2026-11-23 12:55:56'),(140826224,'2026-11-23 12:56:02'),(140826225,'2026-11-23 12:56:03'),(140826226,'2026-11-23 12:56:27'),(140826227,'2026-11-23 12:56:50'),(140826228,'2026-11-23 12:56:53'),(140826229,'2026-11-23 12:57:04'),(140826230,'2026-11-23 12:57:07'),(140826231,'2026-11-23 12:57:20'),(140826232,'2026-11-23 12:58:27'),(140826233,'2026-11-23 12:58:29'),(140826234,'2026-11-23 12:59:06'),(140826235,'2026-11-23 12:59:09'),(140826236,'2026-11-23 12:59:10'),(140826237,'2026-11-23 12:59:30'),(140826238,'2026-11-23 12:59:45'),(140826239,'2026-11-23 12:59:53'),(140826240,'2026-11-23 13:00:17'),(140826241,'2026-11-23 13:00:27'),(140826242,'2026-11-23 13:00:33'),(140826243,'2026-11-23 17:11:02'),(140826244,'2026-11-23 17:21:17'),(140826245,'2026-11-23 17:21:32'),(140826246,'2026-11-23 17:21:35'),(140826247,'2026-11-24 04:46:00'),(140826248,'2026-11-24 04:46:22'),(140826249,'2026-11-24 04:47:02'),(140826250,'2026-11-24 04:47:42'),(140826251,'2026-11-24 04:56:29'),(140826252,'2026-11-24 05:03:33'),(140826253,'2026-11-24 05:03:42'),(140826254,'2026-11-24 05:03:47'),(140826255,'2026-11-24 05:05:12'),(140826256,'2026-11-24 05:05:16'),(140826257,'2026-11-24 05:05:30'),(140826258,'2026-11-24 05:05:37'),(140826259,'2026-11-24 05:07:40'),(140826260,'2026-11-24 05:08:30'),(140826261,'2026-11-24 05:08:37'),(140826262,'2026-11-24 05:09:36'),(140826263,'2026-11-24 05:10:00'),(140826264,'2026-11-24 05:13:10'),(140826265,'2026-11-24 05:19:38'),(140826266,'2026-11-24 05:19:49'),(140826267,'2026-11-24 05:19:52'),(140826268,'2026-11-24 05:21:17'),(140826269,'2026-11-24 05:22:29'),(140826270,'2026-11-24 05:22:42'),(140826271,'2026-11-24 05:23:31'),(140826272,'2026-11-24 05:23:38'),(140826273,'2026-11-24 05:24:01'),(140826274,'2026-11-24 05:24:06'),(140826275,'2026-11-24 05:26:55'),(140826276,'2026-11-24 05:40:58'),(140826277,'2026-11-24 05:41:04'),(140826278,'2026-11-24 05:41:07'),(140826279,'2026-11-24 05:45:30'),(140826280,'2026-11-24 05:45:33'),(140826281,'2026-11-24 05:47:16'),(140826282,'2026-11-24 06:22:19'),(140826283,'2026-11-24 06:22:25'),(140826284,'2026-11-24 06:23:04'),(140826285,'2026-11-24 06:25:27'),(140826286,'2026-11-24 06:30:00'),(140826287,'2026-11-24 06:30:08'),(140826288,'2026-11-24 06:31:40'),(140826289,'2026-11-24 06:47:11'),(140826290,'2026-11-24 06:50:22'),(140826291,'2026-11-24 06:50:26'),(747994250,'2026-11-24 07:56:20'),(747994251,'2026-11-24 07:56:23'),(747994252,'2026-11-24 07:57:38'),(747994253,'2026-11-24 07:57:47'),(747994254,'2026-11-24 08:05:18'),(747994255,'2026-11-24 08:05:24'),(747994256,'2026-11-24 08:36:56'),(747994257,'2026-11-24 08:37:03'),(747994258,'2026-11-24 08:44:26'),(747994259,'2026-11-24 08:44:59'),(747994260,'2026-11-24 08:45:18'),(747994261,'2026-11-24 08:45:19'),(747994262,'2026-11-24 08:45:24'),(747994263,'2026-11-24 08:45:29'),(747994264,'2026-11-24 08:45:43'),(747994265,'2026-11-24 08:46:16'),(747994266,'2026-11-24 08:49:03'),(747994267,'2026-11-24 08:49:03'),(747994268,'2026-11-24 08:49:05'),(747994269,'2026-11-24 08:51:12'),(747994270,'2026-11-24 08:51:16'),(747994271,'2026-11-24 08:51:18'),(747994272,'2026-11-24 08:53:54'),(747994273,'2026-11-24 08:53:55'),(747994274,'2026-11-24 08:53:58'),(747994275,'2026-11-24 12:19:47'),(747994276,'2026-11-24 16:08:49'),(747994277,'2026-11-24 16:09:08'),(747994278,'2026-11-24 18:15:32'),(747994279,'2026-11-24 18:15:59'),(747994280,'2026-11-24 18:45:59'),(747994281,'2026-11-24 18:46:06'),(747994282,'2026-11-24 18:46:38'),(747994283,'2026-11-24 18:48:50'),(747994284,'2026-11-25 04:59:24'),(747994285,'2026-11-25 06:24:42'),(747994286,'2026-11-25 07:12:33'),(747994287,'2026-11-25 07:19:13'),(747994288,'2026-11-25 07:24:09'),(747994289,'2026-11-25 07:24:15'),(747994290,'2026-11-25 07:24:19'),(747994291,'2026-11-25 07:24:40'),(747994292,'2026-11-25 07:25:20'),(747994293,'2026-11-25 07:25:23'),(747994294,'2026-11-25 07:25:24'),(747994295,'2026-11-25 07:25:24'),(747994296,'2026-11-25 07:25:25'),(747994297,'2026-11-25 07:25:25'),(747994298,'2026-11-25 07:25:26'),(747994299,'2026-11-25 07:25:26'),(747994300,'2026-11-25 07:25:26'),(747994301,'2026-11-25 07:25:27'),(747994302,'2026-11-25 07:25:30'),(747994303,'2026-11-25 07:25:30'),(747994304,'2026-11-25 07:25:42'),(747994305,'2026-11-25 07:44:41'),(747994306,'2026-11-25 07:44:50'),(747994307,'2026-11-25 07:46:08'),(747994308,'2026-11-25 09:41:19'),(747994309,'2026-11-25 10:45:57'),(747994310,'2026-11-25 14:49:16'),(747994311,'2026-11-25 14:49:41'),(747994312,'2026-11-25 14:49:53'),(747994313,'2026-11-25 15:59:42'),(747994314,'2026-11-25 16:00:01'),(747994315,'2026-11-25 18:55:28'),(747994316,'2026-11-25 18:55:29'),(747994317,'2026-11-26 05:01:09'),(747994318,'2026-11-26 05:01:38'),(747994319,'2026-11-26 05:24:59'),(747994320,'2026-11-26 05:25:10'),(747994321,'2026-11-26 10:40:35'),(747994322,'2026-11-26 10:40:40'),(747994323,'2026-11-26 12:18:01'),(747994324,'2026-11-26 16:10:02'),(747994325,'2026-11-26 16:10:55'),(747994326,'2026-11-26 17:27:03'),(747994327,'2026-11-26 19:11:48'),(747994328,'2026-11-26 19:27:39'),(747994329,'2026-11-26 19:30:13'),(747994330,'2026-11-27 02:50:04'),(747994331,'2026-11-27 02:50:57'),(747994332,'2026-11-27 03:15:39'),(747994333,'2026-11-27 12:46:29'),(747994334,'2026-11-27 12:55:12'),(747994335,'2026-11-27 14:35:29'),(747994336,'2026-11-27 16:32:26'),(747994337,'2026-11-27 16:32:41'),(747994338,'2026-11-28 09:33:12'),(747994339,'2026-11-28 16:20:06'),(747994340,'2026-11-28 16:20:12'),(747994341,'2026-11-28 19:13:35'),(747994342,'2026-11-30 04:37:07'),(747994343,'2026-11-30 04:37:29'),(747994344,'2026-11-30 05:48:01'),(747994345,'2026-11-30 05:49:41'),(747994346,'2026-11-30 08:07:27'),(747994347,'2026-11-30 08:08:12'),(747994348,'2026-11-30 08:09:54'),(747994362,'2026-12-02 05:17:35'),(747994363,'2026-12-02 05:17:36'),(747994364,'2026-12-02 05:17:36'),(747994365,'2026-12-02 05:17:37'),(747994366,'2026-12-02 05:17:37'),(747994367,'2026-12-02 05:17:37'),(747994368,'2026-12-02 05:17:38'),(747994369,'2026-12-02 05:17:38'),(747994370,'2026-12-02 05:17:39'),(747994371,'2026-12-02 05:17:39'),(747994372,'2026-12-02 05:17:39'),(747994373,'2026-12-02 05:17:40');
/*!40000 ALTER TABLE `processed_updates` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user_event_logs`
--

DROP TABLE IF EXISTS `user_event_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user_event_logs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `telegram_id` bigint NOT NULL,
  `event_type` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL,
  `details` text COLLATE utf8mb4_unicode_ci,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_user_event_logs_event_type` (`event_type`),
  KEY `ix_user_event_logs_telegram_id` (`telegram_id`)
) ENGINE=InnoDB AUTO_INCREMENT=213 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user_event_logs`
--

LOCK TABLES `user_event_logs` WRITE;
/*!40000 ALTER TABLE `user_event_logs` DISABLE KEYS */;
INSERT INTO `user_event_logs` VALUES (83,1127090143,'start','{}','2026-11-24 07:56:20'),(84,1127090143,'button_click','btn_pricing','2026-11-24 07:56:22'),(85,1127090143,'start','{}','2026-11-24 07:57:37'),(86,1127090143,'followup_delivered','{\"step_number\": 2, \"job_id\": 32}','2026-11-24 07:59:40'),(87,8676326809,'start','{}','2026-11-24 08:05:18'),(88,8676326809,'button_click','btn_pricing','2026-11-24 08:05:23'),(89,8314718453,'start','{}','2026-11-24 08:36:55'),(90,8314718453,'button_click','btn_pricing','2026-11-24 08:37:02'),(91,1468419410,'start','{}','2026-11-24 08:44:58'),(92,8314718453,'start','{}','2026-11-24 08:45:19'),(93,1468419410,'button_click','btn_pricing','2026-11-24 08:45:42'),(94,8314718453,'start','{}','2026-11-24 08:49:03'),(95,8314718453,'followup_delivered','{\"step_number\": 2, \"job_id\": 37}','2026-11-24 08:51:04'),(96,1127090143,'user_chat','{\"text\": \"Start\"}','2026-11-24 08:51:16'),(97,1127090143,'start','{}','2026-11-24 08:51:18'),(98,1127090143,'followup_delivered','{\"step_number\": 2, \"job_id\": 38}','2026-11-24 08:53:19'),(99,8314718453,'start','{}','2026-11-24 08:53:54'),(100,8314718453,'followup_delivered','{\"step_number\": 2, \"job_id\": 39}','2026-11-24 08:55:57'),(101,1749062086,'start','{}','2026-11-24 12:19:47'),(102,1749062086,'followup_delivered','{\"step_number\": 2, \"job_id\": 40}','2026-11-24 12:21:49'),(103,7560221624,'start','{}','2026-11-24 16:08:49'),(104,7560221624,'button_click','btn_pricing','2026-11-24 16:09:07'),(105,1198656229,'start','{}','2026-11-24 18:15:31'),(106,1198656229,'button_click','btn_pricing','2026-11-24 18:15:57'),(107,1186576259,'start','{}','2026-11-24 18:45:59'),(108,1159489334,'start','{}','2026-11-24 18:46:05'),(109,1159489334,'button_click','btn_pricing','2026-11-24 18:46:37'),(110,1186576259,'followup_delivered','{\"step_number\": 2, \"job_id\": 43}','2026-11-24 18:48:00'),(111,7823936134,'start','{}','2026-11-24 18:48:49'),(112,7823936134,'followup_delivered','{\"step_number\": 2, \"job_id\": 45}','2026-11-24 18:50:52'),(113,935273618,'start','{}','2026-11-25 04:59:24'),(114,935273618,'followup_delivered','{\"step_number\": 2, \"job_id\": 46}','2026-11-25 05:01:26'),(115,6497485444,'start','{}','2026-11-25 06:24:41'),(116,6497485444,'followup_delivered','{\"step_number\": 2, \"job_id\": 47}','2026-11-25 06:26:59'),(117,7906406494,'start','{}','2026-11-25 07:12:33'),(118,7906406494,'followup_delivered','{\"step_number\": 2, \"job_id\": 48}','2026-11-25 07:14:35'),(119,8441625988,'start','{}','2026-11-25 07:19:12'),(120,8441625988,'followup_delivered','{\"step_number\": 2, \"job_id\": 49}','2026-11-25 07:21:15'),(121,1468419410,'user_chat','{\"text\": \"helloo\"}','2026-11-25 07:24:09'),(122,1468419410,'start','{}','2026-11-25 07:24:14'),(123,1468419410,'opt_out','{}','2026-11-25 07:24:18'),(124,8676326809,'user_chat','{\"text\": \"Hlo\"}','2026-11-25 07:25:42'),(125,1127090143,'admin_dm','{\"text\": \"hello\", \"source\": \"dashboard_chat\"}','2026-11-25 07:44:37'),(126,1127090143,'user_chat','{\"text\": \"See\"}','2026-11-25 07:44:41'),(127,1127090143,'user_chat','{\"text\": \"I want details\"}','2026-11-25 07:44:50'),(128,8676326809,'admin_dm','{\"text\": \"hello\", \"source\": \"dashboard_chat\"}','2026-11-25 07:45:50'),(129,8676326809,'user_chat','{\"text\": \"\\ud83d\\udca6\"}','2026-11-25 07:46:08'),(130,2007037296,'start','{}','2026-11-25 09:41:18'),(131,2007037296,'followup_delivered','{\"step_number\": 2, \"job_id\": 51}','2026-11-25 09:43:20'),(132,2007037296,'admin_dm','{\"text\": \"HLo\", \"source\": \"dashboard_chat\"}','2026-11-25 10:35:34'),(133,8441625988,'admin_dm','{\"text\": \"hlo\", \"source\": \"dashboard_chat\"}','2026-11-25 10:37:33'),(134,935273618,'admin_dm','{\"text\": \"Hlo\", \"source\": \"dashboard_chat\"}','2026-11-25 10:37:40'),(135,7823936134,'admin_dm','{\"text\": \"Hlo\", \"source\": \"dashboard_chat\"}','2026-11-25 10:37:44'),(136,1159489334,'admin_dm','{\"text\": \"Hlo\", \"source\": \"dashboard_chat\"}','2026-11-25 10:37:47'),(137,1186576259,'admin_dm','{\"text\": \"Hlo\", \"source\": \"dashboard_chat\"}','2026-11-25 10:37:53'),(138,1198656229,'admin_dm','{\"text\": \"Hlo\", \"source\": \"dashboard_chat\"}','2026-11-25 10:37:58'),(139,6819468363,'start','{}','2026-11-25 10:45:56'),(140,6819468363,'followup_delivered','{\"step_number\": 2, \"job_id\": 52}','2026-11-25 10:47:58'),(141,8642552326,'start','{}','2026-11-25 14:49:15'),(142,8642552326,'button_click','btn_pricing','2026-11-25 14:49:40'),(143,1522051737,'start','{}','2026-11-25 15:59:41'),(144,1522051737,'button_click','btn_pricing','2026-11-25 16:00:00'),(145,8689299246,'start','{}','2026-11-25 18:55:28'),(146,8689299246,'start','{}','2026-11-25 18:55:29'),(147,8689299246,'followup_delivered','{\"step_number\": 2, \"job_id\": 56}','2026-11-25 18:57:31'),(148,5949647225,'start','{}','2026-11-26 05:01:08'),(149,5949647225,'button_click','btn_pricing','2026-11-26 05:01:37'),(150,1062701325,'start','{}','2026-11-26 05:24:59'),(151,1062701325,'button_click','btn_pricing','2026-11-26 05:25:09'),(152,6003716756,'start','{}','2026-11-26 10:40:34'),(153,6003716756,'button_click','btn_pricing','2026-11-26 10:40:39'),(154,8721922494,'start','{}','2026-11-26 12:18:00'),(155,8721922494,'followup_delivered','{\"step_number\": 2, \"job_id\": 60}','2026-11-26 12:20:18'),(156,1127090143,'admin_dm','{\"text\": \"\", \"media\": [\"/api/uploads/11803995_download.jpg\"], \"source\": \"dashboard_chat\"}','2026-11-26 12:44:34'),(157,8892312743,'start','{}','2026-11-26 16:10:02'),(158,8892312743,'button_click','btn_pricing','2026-11-26 16:10:54'),(159,5549350998,'start','{}','2026-11-26 17:27:02'),(160,5549350998,'followup_delivered','{\"step_number\": 2, \"job_id\": 62}','2026-11-26 17:29:06'),(161,8750329022,'start','{}','2026-11-26 19:11:48'),(162,8750329022,'followup_delivered','{\"step_number\": 2, \"job_id\": 63}','2026-11-26 19:13:49'),(163,6891062213,'start','{}','2026-11-26 19:27:38'),(164,6891062213,'followup_delivered','{\"step_number\": 2, \"job_id\": 64}','2026-11-26 19:29:40'),(165,6891062213,'button_click','btn_pricing','2026-11-26 19:30:12'),(166,5582984464,'start','{}','2026-11-27 02:50:03'),(167,5582984464,'button_click','btn_pricing','2026-11-27 02:50:56'),(168,6271630015,'start','{}','2026-11-27 03:15:39'),(169,6271630015,'followup_delivered','{\"step_number\": 2, \"job_id\": 66}','2026-11-27 03:17:40'),(170,5819420317,'start','{}','2026-11-27 12:46:29'),(171,5819420317,'followup_delivered','{\"step_number\": 2, \"job_id\": 67}','2026-11-27 12:48:30'),(172,8603243016,'start','{}','2026-11-27 14:35:28'),(173,8603243016,'followup_delivered','{\"step_number\": 2, \"job_id\": 68}','2026-11-27 14:37:31'),(174,7896148778,'start','{}','2026-11-27 16:32:26'),(175,7896148778,'button_click','btn_pricing','2026-11-27 16:32:39'),(176,7955097193,'start','{}','2026-11-28 09:33:12'),(177,7955097193,'followup_delivered','{\"step_number\": 2, \"job_id\": 70}','2026-11-28 09:35:13'),(178,1620536624,'start','{}','2026-11-28 16:20:06'),(179,1620536624,'button_click','btn_pricing','2026-11-28 16:20:11'),(180,1543377974,'start','{}','2026-11-28 19:13:35'),(181,1543377974,'followup_delivered','{\"step_number\": 2, \"job_id\": 72}','2026-11-28 19:15:36'),(182,6966014733,'start','{}','2026-11-30 04:37:07'),(183,6966014733,'button_click','btn_pricing','2026-11-30 04:37:28'),(184,7208587852,'start','{}','2026-11-30 05:48:01'),(185,7208587852,'button_click','btn_pricing','2026-11-30 05:49:40'),(186,6663913056,'start','{}','2026-11-30 08:07:27'),(187,6663913056,'button_click','btn_pricing','2026-11-30 08:08:11'),(188,6851367302,'start','{}','2026-11-30 08:09:54'),(189,6851367302,'followup_delivered','{\"step_number\": 2, \"job_id\": 76}','2026-11-30 08:11:55'),(190,5868966689,'start','{}','2026-12-02 05:17:35'),(191,6144494991,'start','{}','2026-12-02 05:17:35'),(192,1079226574,'start','{}','2026-12-02 05:17:36'),(193,5372868481,'start','{}','2026-12-02 05:17:36'),(194,1283835907,'start','{}','2026-12-02 05:17:37'),(195,5483609967,'start','{}','2026-12-02 05:17:37'),(196,916229530,'start','{}','2026-12-02 05:17:38'),(197,979485185,'start','{}','2026-12-02 05:17:38'),(198,173588740,'start','{}','2026-12-02 05:17:38'),(199,7344829599,'start','{}','2026-12-02 05:17:39'),(200,7344829599,'user_chat','{\"text\": \"Hello\"}','2026-12-02 05:17:39'),(201,1935858461,'start','{}','2026-12-02 05:17:39'),(202,5868966689,'followup_delivered','{\"step_number\": 2, \"job_id\": 77}','2026-12-02 05:19:36'),(203,6144494991,'followup_delivered','{\"step_number\": 2, \"job_id\": 78}','2026-12-02 05:19:38'),(204,1079226574,'followup_delivered','{\"step_number\": 2, \"job_id\": 79}','2026-12-02 05:19:39'),(205,5372868481,'followup_delivered','{\"step_number\": 2, \"job_id\": 80}','2026-12-02 05:19:39'),(206,1283835907,'followup_delivered','{\"step_number\": 2, \"job_id\": 81}','2026-12-02 05:19:39'),(207,5483609967,'followup_delivered','{\"step_number\": 2, \"job_id\": 82}','2026-12-02 05:19:40'),(208,916229530,'followup_delivered','{\"step_number\": 2, \"job_id\": 83}','2026-12-02 05:19:42'),(209,979485185,'followup_delivered','{\"step_number\": 2, \"job_id\": 84}','2026-12-02 05:19:43'),(210,173588740,'followup_delivered','{\"step_number\": 2, \"job_id\": 85}','2026-12-02 05:19:43'),(211,7344829599,'followup_delivered','{\"step_number\": 2, \"job_id\": 86}','2026-12-02 05:19:43'),(212,1935858461,'followup_delivered','{\"step_number\": 2, \"job_id\": 87}','2026-12-02 05:19:44');
/*!40000 ALTER TABLE `user_event_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `telegram_id` bigint NOT NULL AUTO_INCREMENT,
  `chat_id` bigint NOT NULL,
  `username` varchar(128) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `first_name` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL,
  `last_name` varchar(256) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `full_name` varchar(512) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `language_code` varchar(32) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `step` int NOT NULL,
  `extra_data` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  PRIMARY KEY (`telegram_id`),
  KEY `ix_users_chat_id` (`chat_id`),
  KEY `ix_users_username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=8892312744 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (173588740,173588740,'kbodani','kaushal','bodani',NULL,NULL,0,'{}','2026-12-02 05:17:38','2026-12-02 05:17:38'),(916229530,916229530,'Santoshrocky','SantoshRocky',NULL,NULL,NULL,0,'{}','2026-12-02 05:17:38','2026-12-02 05:17:38'),(935273618,935273618,NULL,'Akshay','Tandel',NULL,NULL,0,'{}','2026-11-25 04:59:24','2026-11-25 04:59:24'),(979485185,979485185,'besttradingtools12','Best trading','Tools',NULL,NULL,0,'{}','2026-12-02 05:17:38','2026-12-02 05:17:38'),(1062701325,1062701325,'TejyaD','Tejya',NULL,NULL,NULL,0,'{}','2026-11-26 05:24:59','2026-11-26 05:25:09'),(1079226574,1079226574,'skyomgg','ABHI','Junction',NULL,NULL,0,'{}','2026-12-02 05:17:36','2026-12-02 05:17:36'),(1127090143,1127090143,'Loki2714','Lokesh','Patel',NULL,NULL,0,'{}','2026-11-24 07:56:20','2026-11-25 07:44:50'),(1159489334,1159489334,NULL,'adj',NULL,NULL,NULL,0,'{}','2026-11-24 18:46:05','2026-11-24 18:46:37'),(1186576259,1186576259,'joshi11111','Joshi',NULL,NULL,NULL,0,'{}','2026-11-24 18:45:59','2026-11-24 18:45:59'),(1198656229,1198656229,NULL,'Suraj','Publication',NULL,NULL,0,'{}','2026-11-24 18:15:31','2026-11-24 18:15:57'),(1283835907,1283835907,'BharatGoldSignals7','BharatGoldSignals',NULL,NULL,NULL,0,'{}','2026-12-02 05:17:37','2026-12-02 05:17:37'),(1468419410,1468419410,'Adarshhhh28','Adarsh','Kaushal',NULL,NULL,0,'{}','2026-11-24 08:44:58','2026-11-25 07:25:30'),(1522051737,1522051737,'Jjjfhvb','Gfgg',NULL,NULL,NULL,0,'{}','2026-11-25 15:59:41','2026-11-25 16:00:00'),(1543377974,1543377974,'vikram_rj13','彡[ᴠɪᴋʀᴀᴍ.ʀᴊ13]彡',NULL,NULL,NULL,0,'{}','2026-11-28 19:13:35','2026-11-28 19:13:35'),(1620536624,1620536624,'irshad2100','Irshad','Mansuri',NULL,NULL,0,'{}','2026-11-28 16:20:06','2026-11-28 16:20:11'),(1749062086,1749062086,'EXPERT_ELT','Expert -','ELT™',NULL,NULL,0,'{}','2026-11-24 12:19:47','2026-11-24 12:19:47'),(1935858461,1935858461,'Soldier_on_chart','Soldier on','Chart',NULL,NULL,0,'{}','2026-12-02 05:17:39','2026-12-02 05:17:39'),(2007037296,2007037296,NULL,'Deepak Kumar',NULL,NULL,NULL,0,'{}','2026-11-25 09:41:18','2026-11-25 09:41:18'),(5372868481,5372868481,NULL,'kodag','Amol Sk',NULL,NULL,0,'{}','2026-12-02 05:17:36','2026-12-02 05:17:36'),(5483609967,5483609967,'Vikrm06','Vikrm',NULL,NULL,NULL,0,'{}','2026-12-02 05:17:37','2026-12-02 05:17:37'),(5549350998,5549350998,'zoom_clf','K','K',NULL,NULL,0,'{}','2026-11-26 17:27:02','2026-11-26 17:27:02'),(5582984464,5582984464,NULL,'Vin',NULL,NULL,NULL,0,'{}','2026-11-27 02:50:03','2026-11-27 02:50:56'),(5819420317,5819420317,'ItMrcool','Mr cool',NULL,NULL,NULL,0,'{}','2026-11-27 12:46:29','2026-11-27 12:46:29'),(5868966689,5868966689,'ChartistShashi','Chartist','Shashi',NULL,NULL,0,'{}','2026-12-02 05:17:35','2026-12-02 05:17:35'),(5949647225,5949647225,'Collegegaya','College',NULL,NULL,NULL,0,'{}','2026-11-26 05:01:08','2026-11-26 05:01:37'),(6003716756,6003716756,'nthg456','Nthg',NULL,NULL,NULL,0,'{}','2026-11-26 10:40:34','2026-11-26 10:40:39'),(6144494991,6144494991,'Sg_Sir','Dr. Supratim','Ghosh',NULL,NULL,0,'{}','2026-12-02 05:17:35','2026-12-02 05:17:35'),(6271630015,6271630015,NULL,'Siddhant','YT',NULL,NULL,0,'{}','2026-11-27 03:15:39','2026-11-27 03:15:39'),(6497485444,6497485444,NULL,'Suraj','Kushwaha',NULL,NULL,0,'{}','2026-11-25 06:24:41','2026-11-25 06:24:41'),(6663913056,6663913056,'Avd7099','AAA',NULL,NULL,NULL,0,'{}','2026-11-30 08:07:26','2026-11-30 08:08:11'),(6819468363,6819468363,NULL,'Ss',NULL,NULL,NULL,0,'{}','2026-11-25 10:45:56','2026-11-25 10:45:56'),(6851367302,6851367302,'Saad5416','Max',NULL,NULL,NULL,0,'{}','2026-11-30 08:09:54','2026-11-30 08:09:54'),(6891062213,6891062213,NULL,'Vikash Kumar Saxena',NULL,NULL,NULL,0,'{}','2026-11-26 19:27:38','2026-11-26 19:30:12'),(6966014733,6966014733,'x_alex01','ALEX',NULL,NULL,NULL,0,'{}','2026-11-30 04:37:07','2026-11-30 04:37:28'),(7208587852,7208587852,'RajSoftware8','Software & Scanner','Raj',NULL,NULL,0,'{}','2026-11-30 05:48:01','2026-11-30 05:49:40'),(7344829599,7344829599,'Ashokgurustockmarket','ASHOK GURU','STOCK MARKET',NULL,NULL,0,'{}','2026-12-02 05:17:39','2026-12-02 05:17:39'),(7560221624,7560221624,'ujjalsk8509','Ujjal','Sk',NULL,NULL,0,'{}','2026-11-24 16:08:49','2026-11-24 16:09:07'),(7823936134,7823936134,NULL,'Sypiso',NULL,NULL,NULL,0,'{}','2026-11-24 18:48:49','2026-11-24 18:48:49'),(7896148778,7896148778,'PANKAJTDBULLL','pankajnandi','WHAT APP BACKUP USA',NULL,NULL,0,'{}','2026-11-27 16:32:26','2026-11-27 16:32:39'),(7906406494,7906406494,NULL,'Shubh','Jaiswal',NULL,NULL,0,'{}','2026-11-25 07:12:33','2026-11-25 07:12:33'),(7955097193,7955097193,NULL,'Manindra','Saini',NULL,NULL,0,'{}','2026-11-28 09:33:12','2026-11-28 09:33:12'),(8314718453,8314718453,'neerajkudewangan','Neeraj','Dewangan',NULL,NULL,0,'{}','2026-11-24 08:36:55','2026-11-24 08:53:57'),(8441625988,8441625988,NULL,'Trading',NULL,NULL,NULL,0,'{}','2026-11-25 07:19:12','2026-11-25 07:19:12'),(8603243016,8603243016,NULL,'PANKAJKUMAR','NAYI',NULL,NULL,0,'{}','2026-11-27 14:35:28','2026-11-27 14:35:28'),(8642552326,8642552326,'FALCONFX09','FALCON 🏴',NULL,NULL,NULL,0,'{}','2026-11-25 14:49:15','2026-11-25 14:49:40'),(8676326809,8676326809,'Fxtripathi','Tripathi','Ji',NULL,NULL,0,'{}','2026-11-24 08:05:18','2026-11-25 07:46:08'),(8689299246,8689299246,'TraderSameer1','Sameer',NULL,NULL,NULL,0,'{}','2026-11-25 18:55:28','2026-11-25 18:55:29'),(8721922494,8721922494,NULL,'Tiwari',NULL,NULL,NULL,0,'{}','2026-11-26 12:18:00','2026-11-26 12:18:00'),(8750329022,8750329022,'Arav_singh_ji','ARAV','Singh',NULL,NULL,0,'{}','2026-11-26 19:11:48','2026-11-26 19:11:48'),(8892312743,8892312743,NULL,'Bittronexa',NULL,NULL,NULL,0,'{}','2026-11-26 16:10:02','2026-11-26 16:10:54');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'lokesh_papaertrade_bot'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-02 10:58:59
