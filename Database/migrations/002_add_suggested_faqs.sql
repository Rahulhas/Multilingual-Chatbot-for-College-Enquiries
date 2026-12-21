USE college_chatbot;

ALTER TABLE messages
  ADD COLUMN suggested_faqs_json JSON NULL AFTER sources_json;
