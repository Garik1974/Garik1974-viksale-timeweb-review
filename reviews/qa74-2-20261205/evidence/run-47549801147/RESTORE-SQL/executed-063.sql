SELECT chat_only_private,settlement_id,JSON_UNQUOTE(JSON_EXTRACT(custom_data,'$.local_test')) FROM ads WHERE id=74201;
