# AYANBOX Web Panel

ব্রাউজার থেকে AYANBOX-এর ফাইল দেখা ও ডাউনলোড করার ওয়েব প্যানেল।
নিয়ন্ত্রণ হয় AYANBOX ADMIN অ্যাপ দিয়ে: "AYAN Admin" টপিকে সাধারণ মেসেজ
পাঠালেই সাইট চালু/বন্ধ, অ্যাক্সেস কোড সেট, স্ট্যাটাস দেখা হয়।

## ফিচার (ভার্সন ১)
- হোম পেজে সব ফোল্ডার (টপিক) ও ফাইলের তালিকা
- ব্রাউজার থেকে সরাসরি ডাউনলোড (সাইজ লিমিট নেই, টেলিগ্রাম থেকে স্ট্রিম হয়)
- অ্যাডমিন চাইলে সাইটে ঢুকতে অ্যাক্সেস কোড লাগবে
- অ্যাডমিন অ্যাপের কমান্ড: status/স্ট্যাটাস, open/ওপেন, close/ক্লোজ,
  code 1234/কোড 1234, files/ফাইল, help/হেল্প

## প্রয়োজনীয় সেটিং (Environment variables)
- API_ID, API_HASH : my.telegram.org অ্যাপ (ayanstorage) থেকে
- TG_SESSION : একবার login.py চালিয়ে পাওয়া সেশন স্ট্রিং (নতুন লগইন,
  ফোনে OTP আসবে)
- DRIVE_GROUP : ড্রাইভ গ্রুপের নাম (ডিফল্ট "AYAN Drive")
- ADMIN_GROUP : অ্যাডমিন ফোরামের নাম (ডিফল্ট "AYAN Admin")
- PORT : সার্ভার পোর্ট (Render নিজে দেয়)

## লোকাল টেস্ট
pip install -r requirements.txt
python3 login.py   # একবারই, ফোনে আসা কোড দিয়ে
TG_SESSION=... API_ID=... API_HASH=... python3 server.py

## Render.com এ ফ্রি ডিপ্লয়
1. render.com এ সাইন আপ → New → Web Service → এই ফোল্ডারটা GitHub এ দাও
2. Build command: pip install -r requirements.txt
3. Start command: python3 server.py
4. Environment এ উপরের ভ্যালুগুলো বসাও
5. ফ্রি প্ল্যানে ১৫ মিনিট কেউ ঢুকলে সার্ভার ঘুমিয়ে যায়; পরে ঢুকলে
   ৩০-৫০ সেকেন্ড লাগে জাগতে।
