import os
import random
import csv
import datetime
from pathlib import Path
from flask import Flask
from app.models.models import db, User, State, City, TouristPlace, Review, WeatherData, CrowdData

# Primary settings
CATEGORIES = ["Religious Site", "Monument", "Heritage / UNESCO Site", "Natural / Other"]
SEASONS = ["Summer", "Winter", "Monsoon"]
DAYS_OF_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# Mapping specific database categories to macro ML categories in the CSV
MACRO_CATEGORY_MAP = {
    "Religious Site": "Religious",
    "Monument": "Heritage",
    "Heritage / UNESCO Site": "Heritage",
    "Natural / Other": "Nature"
}

PLACES_DATA = [
    {
        "name": "Taj Mahal",
        "city": "Agra",
        "state": "Uttar Pradesh",
        "category": "Monument",
        "entry_fee": 50.0,
        "rating": 4.9,
        "timings": "6:00 AM–6:30 PM",
        "description": "An ivory-white marble mausoleum built by Emperor Shah Jahan in memory of his wife Mumtaz Mahal. A UNESCO World Heritage Site and one of the New Seven Wonders of the World, celebrated for its symmetry, Persian gardens and intricate inlay work.",
        "history": "Commissioned in 1631 by Mughal Emperor Shah Jahan to house the tomb of his favorite wife, Mumtaz Mahal; it also houses the tomb of Shah Jahan himself.",
        "latitude": 27.1751,
        "longitude": 78.0421,
        "image_url": "/static/images/bharat tourism website images1.png,/static/images/bharat tourism website images2.png,/static/images/bharat tourism website images3.png"
    },
    {
        "name": "Golden Temple (Harmandir Sahib)",
        "city": "Amritsar",
        "state": "Punjab",
        "category": "Religious Site",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "24 hrs",
        "description": "The holiest shrine of Sikhism, its sanctum is plated in gold and sits amid the sacred Amrit Sarovar tank. The temple's free community kitchen (langar) feeds thousands of visitors daily regardless of faith.",
        "history": "Founded in 1577 by Guru Ram Das. Gold gilding was added by Maharaja Ranjit Singh in 1830. Operates the world's largest free community kitchen (Langar).",
        "latitude": 31.6200,
        "longitude": 74.8765,
        "image_url": "/static/images/bharat tourism website images4.png,/static/images/bharat tourism website images5.png,/static/images/bharat tourism website images6.png"
    },
    {
        "name": "Red Fort (Lal Qila)",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Monument",
        "entry_fee": 35.0,
        "rating": 4.5,
        "timings": "9:30 AM–4:30 PM",
        "description": "A massive 17th-century Mughal fortress of red sandstone that served as the main residence of Mughal emperors for nearly 200 years. A UNESCO World Heritage Site and venue of India's Independence Day flag hoisting.",
        "history": "Built by Emperor Shah Jahan in 1638 when he decided to shift his capital from Agra to Delhi. Site of annual Independence Day celebrations.",
        "latitude": 28.6562,
        "longitude": 77.2410,
        "image_url": "/static/images/bharat tourism website images7.png,/static/images/bharat tourism website images8.png,/static/images/bharat tourism website images9.png"
    },
    {
        "name": "Qutub Minar",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 35.0,
        "rating": 4.6,
        "timings": "7:00 AM–5:00 PM",
        "description": "A soaring 73-metre tower of victory built in 1193, the tallest brick minaret in the world. Part of a UNESCO World Heritage complex featuring intricate carvings and the famous rust-resistant Iron Pillar.",
        "history": "Initiated by Qutb-ud-din Aibak in 1192 and completed by Iltutmish. Designated as a UNESCO World Heritage site.",
        "latitude": 28.5244,
        "longitude": 77.1855,
        "image_url": "/static/images/bharat tourism website images10.png,/static/images/bharat tourism website images11.png,/static/images/bharat tourism website images12.png"
    },
    {
        "name": "Humayun's Tomb",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 40.0,
        "rating": 4.7,
        "timings": "6:00 AM–6:00 PM",
        "description": "The garden-tomb of Mughal Emperor Humayun, built in 1570, was the first structure to use the Persian charbagh garden style in India and inspired the design of the Taj Mahal. A UNESCO World Heritage Site.",
        "history": "Commissioned by Humayun's chief consort Bega Begum in 1558. Designed by Persian architects Mirak Mirza Ghiyas and his son.",
        "latitude": 28.5893,
        "longitude": 77.2507,
        "image_url": "/static/images/bharat tourism website images13.png,/static/images/bharat tourism website images14.png,/static/images/bharat tourism website images15.png"
    },
    {
        "name": "India Gate",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Monument",
        "entry_fee": 0.0,
        "rating": 4.7,
        "timings": "24 hrs",
        "description": "A 42-metre war memorial arch dedicated to the 70,000 Indian soldiers who died in World War I. The eternal flame, Amar Jawan Jyoti, honours India's unknown soldiers at its base.",
        "history": "Designed by Sir Edwin Lutyens and unveiled in 1931. Features the eternal flame (Amar Jawan Jyoti) beneath its arch.",
        "latitude": 28.6129,
        "longitude": 77.2295,
        "image_url": "/static/images/bharat tourism website images16.png,/static/images/bharat tourism website images17.png,/static/images/bharat tourism website images18.png"
    },
    {
        "name": "Lotus Temple",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Religious Site",
        "entry_fee": 0.0,
        "rating": 4.6,
        "timings": "9:00 AM–5:00 PM",
        "description": "A Bahá'í House of Worship shaped like a blooming lotus flower, built from 27 free-standing marble petals. Open to people of all religions for silent prayer and meditation, it is among the most visited buildings in the world.",
        "history": "Dedicated in December 1986. Designed by Iranian-Canadian architect Fariborz Sahba, constructed with 27 free-standing marble petals.",
        "latitude": 28.5535,
        "longitude": 77.2588,
        "image_url": "/static/images/bharat tourism website images19.png,/static/images/bharat tourism website images20.png,/static/images/bharat tourism website images21.png"
    },
    {
        "name": "Akshardham Temple",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Religious Site",
        "entry_fee": 250.0,
        "rating": 4.8,
        "timings": "9:30 AM–6:30 PM",
        "description": "A sprawling modern Hindu temple complex showcasing traditional Indian architecture, intricate stone carvings, exhibitions on Indian culture, and a musical fountain show narrating the cycle of life.",
        "history": "Opened in November 2005, constructed by Bochasanwasi Shri Akshar Purushottam Swaminarayan Sanstha (BAPS) using traditional materials without structural steel.",
        "latitude": 28.6127,
        "longitude": 77.2773,
        "image_url": "/static/images/bharat tourism website images22.png,/static/images/bharat tourism website images23.png,/static/images/bharat tourism website images24.png"
    },
    {
        "name": "Hawa Mahal",
        "city": "Jaipur",
        "state": "Rajasthan",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 50.0,
        "rating": 4.6,
        "timings": "9:00 AM–5:00 PM",
        "description": "The 'Palace of Winds', a five-storey pink sandstone façade with 953 small latticed windows (jharokhas), was built so royal women could observe street festivities unseen. A landmark of Jaipur's Pink City.",
        "history": "Built in 1799 by Maharaja Sawai Pratap Singh. Designed by Lal Chand Ustad in the shape of Lord Krishna's crown to allow royal women to observe street life.",
        "latitude": 26.9239,
        "longitude": 75.8267,
        "image_url": "/static/images/bharat tourism website images25.png,/static/images/bharat tourism website images26.png,/static/images/bharat tourism website images27.png"
    },
    {
        "name": "Amber Fort",
        "city": "Jaipur",
        "state": "Rajasthan",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 100.0,
        "rating": 4.8,
        "timings": "8:00 AM–5:30 PM",
        "description": "A majestic hilltop fort of pale yellow and pink sandstone overlooking Maota Lake, known for its artistic Hindu-style elements, mirrored Sheesh Mahal and elephant-back approach. Part of the UNESCO-listed Hill Forts of Rajasthan.",
        "history": "Constructed by Raja Man Singh I in 1592 and expanded by Jai Singh I. Perched atop Amer hill overlooking Maota Lake.",
        "latitude": 26.9855,
        "longitude": 75.8513,
        "image_url": "/static/images/bharat tourism website images28.png,/static/images/bharat tourism website images29.png,/static/images/bharat tourism website images30.png"
    },
    {
        "name": "City Palace",
        "city": "Udaipur",
        "state": "Rajasthan",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 300.0,
        "rating": 4.8,
        "timings": "9:30 AM–5:30 PM",
        "description": "A grand palace complex on the banks of Lake Pichola, blending Rajasthani and Mughal architecture with courtyards, arches, towers and museums showcasing royal artefacts of the Mewar dynasty.",
        "history": "Built over a period of nearly 400 years starting in 1559 by Maharana Udai Singh II of the Mewar dynasty.",
        "latitude": 24.5764,
        "longitude": 73.6835,
        "image_url": "/static/images/bharat tourism website images31.png,/static/images/bharat tourism website images32.png,/static/images/bharat tourism website images33.png"
    },
    {
        "name": "Mehrangarh Fort",
        "city": "Jodhpur",
        "state": "Rajasthan",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 150.0,
        "rating": 4.9,
        "timings": "9:00 AM–5:00 PM",
        "description": "One of India's largest forts, perched 120 metres above the Blue City on a rocky hill, encircled by imposing walls and housing ornate palaces, a museum and panoramic views of Jodhpur.",
        "history": "Founded around 1459 by Rao Jodha. Houses a world-class museum showcasing palanquins, royal cradles, armory, and heritage artifacts.",
        "latitude": 26.2978,
        "longitude": 73.0184,
        "image_url": "/static/images/bharat tourism website images34.png,/static/images/bharat tourism website images35.png,/static/images/bharat tourism website images36.png"
    },
    {
        "name": "Meenakshi Amman Temple",
        "city": "Madurai",
        "state": "Tamil Nadu",
        "category": "Religious Site",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "5:00 AM–9:30 PM",
        "description": "A dazzling Dravidian-style temple dedicated to Goddess Meenakshi and Lord Sundareswarar, famous for its 14 towering gopurams covered in thousands of painted mythological sculptures.",
        "history": "Dedicated to Goddess Meenakshi (Parvati) and Sundareswarar (Shiva). Rebuilt in its current form in the 16th–17th centuries by Nayak rulers.",
        "latitude": 9.9195,
        "longitude": 78.1193,
        "image_url": "/static/images/bharat tourism website images37.png,/static/images/bharat tourism website images38.png,/static/images/bharat tourism website images39.png"
    },
    {
        "name": "Brihadeeswarar Temple",
        "city": "Thanjavur",
        "state": "Tamil Nadu",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "6:00 AM–12:30 PM, 4:00 PM–8:30 PM",
        "description": "A magnificent 11th-century Chola-era temple dedicated to Shiva, part of the UNESCO 'Great Living Chola Temples'. Its 66-metre vimana (tower) was among the tallest structures in the world at the time of construction.",
        "history": "Built by Chola Emperor Rajaraja I between 1003 and 1010 AD. Fully crafted of granite and noted for its massive monolithic Kumbam (dome) at the top.",
        "latitude": 10.7828,
        "longitude": 79.1318,
        "image_url": "/static/images/bharat tourism website images40.png,/static/images/bharat tourism website images41.png,/static/images/bharat tourism website images42.png"
    },
    {
        "name": "Mahabalipuram Shore Temple",
        "city": "Mahabalipuram",
        "state": "Tamil Nadu",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 40.0,
        "rating": 4.7,
        "timings": "6:00 AM–6:00 PM",
        "description": "A cluster of 7th-8th century rock-cut shrines and monolithic rathas on the Bay of Bengal coast, including the iconic Shore Temple. A UNESCO World Heritage Site reflecting early Pallava dynasty artistry.",
        "history": "Constructed under King Narasimhavarman II in 700–728 AD. One of the oldest structural stone temples of Southern India.",
        "latitude": 12.6160,
        "longitude": 80.1983,
        "image_url": "/static/images/bharat tourism website images43.png,/static/images/bharat tourism website images44.png,/static/images/bharat tourism website images45.png"
    },
    {
        "name": "Hampi",
        "city": "Hampi",
        "state": "Karnataka",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 40.0,
        "rating": 4.9,
        "timings": "6:00 AM–6:00 PM",
        "description": "The ruins of Vijayanagara, once one of the richest cities in the world, scattered with stone chariots, temple complexes and boulder-strewn landscapes. A UNESCO World Heritage Site offering a vivid window into medieval India.",
        "history": "Capital of the Vijayanagara Empire in the 14th century. Conquered and left in ruins in 1565 after the Battle of Talikota.",
        "latitude": 15.3350,
        "longitude": 76.4600,
        "image_url": "/static/images/bharat tourism website images46.png,/static/images/bharat tourism website images47.png,/static/images/bharat tourism website images48.png"
    },
    {
        "name": "Mysore Palace",
        "city": "Mysuru",
        "state": "Karnataka",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 100.0,
        "rating": 4.8,
        "timings": "10:00 AM–5:30 PM",
        "description": "The opulent former seat of the Wadiyar dynasty, famed for its Indo-Saracenic architecture, stained-glass domes and dazzling illumination of nearly 100,000 lights during the Dussehra festival.",
        "history": "Official residence of the Wadiyar dynasty who ruled Mysore. Rebuilt in 1912 after the wooden old palace burnt down during a wedding.",
        "latitude": 12.3052,
        "longitude": 76.6552,
        "image_url": "/static/images/bharat tourism website images49.png,/static/images/bharat tourism website images50.png,/static/images/bharat tourism website images51.png"
    },
    {
        "name": "Ajanta Caves",
        "city": "Aurangabad",
        "state": "Maharashtra",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 40.0,
        "rating": 4.8,
        "timings": "9:00 AM–5:00 PM",
        "description": "A set of 30 rock-cut Buddhist cave monuments dating from the 2nd century BCE, renowned for exquisite paintings and sculptures depicting the life of the Buddha. A UNESCO World Heritage Site.",
        "history": "Dates from 2nd century BCE to 480 CE. Rediscovered in 1819 by British officer John Smith during a tiger hunting expedition.",
        "latitude": 20.5519,
        "longitude": 75.7033,
        "image_url": "/static/images/bharat tourism website images52.png,/static/images/bharat tourism website images53.png,/static/images/bharat tourism website images54.png"
    },
    {
        "name": "Ellora Caves",
        "city": "Aurangabad",
        "state": "Maharashtra",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 40.0,
        "rating": 4.9,
        "timings": "6:00 AM–6:00 PM",
        "description": "A UNESCO World Heritage complex of 34 rock-cut Hindu, Buddhist and Jain monuments, centred on the awe-inspiring Kailasa Temple, carved from a single rock and one of the largest monolithic structures on Earth.",
        "history": "Constructed between the 6th and 10th centuries CE under Rashtrakuta and Yadava dynasties. Kailash Temple is carved out of a single monolithic rock.",
        "latitude": 20.0268,
        "longitude": 75.1779,
        "image_url": "/static/images/bharat tourism website images55.png,/static/images/bharat tourism website images56.png,/static/images/bharat tourism website images57.png"
    },
    {
        "name": "Gateway of India",
        "city": "Mumbai",
        "state": "Maharashtra",
        "category": "Monument",
        "entry_fee": 0.0,
        "rating": 4.6,
        "timings": "24 hrs",
        "description": "An arch monument of yellow basalt built in 1924 to commemorate the visit of King George V, overlooking the Arabian Sea. It remains Mumbai's most iconic landmark and a gateway for ferries to Elephanta Island.",
        "history": "Erected to commemorate the landing of King George V and Queen Mary at Apollo Bunder in 1911. Completed in 1924.",
        "latitude": 18.9220,
        "longitude": 72.8347,
        "image_url": "/static/images/bharat tourism website images58.png,/static/images/bharat tourism website images59.png,/static/images/bharat tourism website images60.png"
    },
    {
        "name": "Elephanta Caves",
        "city": "Mumbai",
        "state": "Maharashtra",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 40.0,
        "rating": 4.6,
        "timings": "9:00 AM–5:30 PM (Closed on Mondays)",
        "description": "A network of rock-cut cave temples on Elephanta Island dedicated to Lord Shiva, famous for the colossal Trimurti sculpture. A UNESCO World Heritage Site accessible by a short ferry ride from Mumbai.",
        "history": "Carved around the 5th to 7th centuries AD. The island was named 'Elephanta' by Portuguese explorers after finding a large stone elephant sculpture near the shore.",
        "latitude": 18.9633,
        "longitude": 72.9315,
        "image_url": "/static/images/bharat tourism website images61.png,/static/images/bharat tourism website images62.png,/static/images/bharat tourism website images63.png"
    },
    {
        "name": "Khajuraho Group of Monuments",
        "city": "Chhatarpur",
        "state": "Madhya Pradesh",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 40.0,
        "rating": 4.8,
        "timings": "6:00 AM–6:00 PM",
        "description": "A cluster of medieval Hindu and Jain temples celebrated for their exceptional architecture and elaborate erotic and mythological sculptures. A UNESCO World Heritage Site reflecting Chandela dynasty craftsmanship.",
        "history": "Built between 950 and 1050 AD by the Chandela Dynasty. Famous for Kandariya Mahadeva Temple and their architectural details.",
        "latitude": 24.8518,
        "longitude": 79.9214,
        "image_url": "/static/images/bharat tourism website images64.png,/static/images/bharat tourism website images65.png,/static/images/bharat tourism website images66.png"
    },
    {
        "name": "Sanchi Stupa",
        "city": "Sanchi",
        "state": "Madhya Pradesh",
        "category": "Religious Site",
        "entry_fee": 40.0,
        "rating": 4.7,
        "timings": "6:30 AM–6:30 PM",
        "description": "India's oldest stone structure and one of the most important Buddhist monuments, commissioned by Emperor Ashoka in the 3rd century BCE. A UNESCO World Heritage Site with richly carved gateways (toranas).",
        "history": "Originally commissioned by Emperor Ashoka the Great in the 3rd century BCE. Its nucleus was a simple hemispherical brick structure built over the relics of Buddha.",
        "latitude": 23.4792,
        "longitude": 77.7397,
        "image_url": "/static/images/bharat tourism website images67.png,/static/images/bharat tourism website images68.png,/static/images/bharat tourism website images69.png"
    },
    {
        "name": "Sun Temple, Konark",
        "city": "Konark",
        "state": "Odisha",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 40.0,
        "rating": 4.8,
        "timings": "6:00 AM–8:00 PM",
        "description": "A 13th-century temple designed as a colossal stone chariot for the Sun God, complete with 24 intricately carved wheels and seven horses. A UNESCO World Heritage Site and masterpiece of Kalinga architecture.",
        "history": "Built by King Narasimhadeva I of the Eastern Ganga Dynasty around 1250 CE to honor Surya, the Sun God.",
        "latitude": 19.8876,
        "longitude": 86.0945,
        "image_url": "/static/images/bharat tourism website images70.png,/static/images/bharat tourism website images71.png,/static/images/bharat tourism website images72.png"
    },
    {
        "name": "Varanasi Ghats",
        "city": "Varanasi",
        "state": "Uttar Pradesh",
        "category": "Religious Site",
        "entry_fee": 0.0,
        "rating": 4.8,
        "timings": "24 hrs",
        "description": "A string of riverfront steps along the sacred Ganges in one of the world's oldest continuously inhabited cities. Pilgrims gather for ritual bathing and the evening Ganga Aarti ceremony amid centuries-old temples.",
        "history": "Ancient riverbank steps established centuries ago; places like Dashashwamedh and Manikarnika Ghats hold profound religious significance in Hinduism.",
        "latitude": 25.3076,
        "longitude": 83.0083,
        "image_url": "/static/images/bharat tourism website images73.png,/static/images/bharat tourism website images74.png,/static/images/bharat tourism website images75.png"
    },
    {
        "name": "Fatehpur Sikri",
        "city": "Fatehpur Sikri",
        "state": "Uttar Pradesh",
        "category": "Heritage / UNESCO Site",
        "entry_fee": 50.0,
        "rating": 4.5,
        "timings": "Sunrise–Sunset",
        "description": "A perfectly preserved Mughal city built by Emperor Akbar in the 16th century, featuring red sandstone palaces, courts and the grand Buland Darwaza gate. A UNESCO World Heritage Site abandoned soon after completion due to water scarcity.",
        "history": "Served as the capital of the Mughal Empire from 1571 to 1585. Abandoned due to water shortage, it remains a beautifully preserved ghost city.",
        "latitude": 27.0945,
        "longitude": 77.6679,
        "image_url": "/static/images/bharat tourism website images76.png,/static/images/bharat tourism website images77.png,/static/images/bharat tourism website images78.png"
    },
    {
        "name": "Vaishno Devi Shrine",
        "city": "Katra",
        "state": "Jammu & Kashmir",
        "category": "Religious Site",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "24 hrs",
        "description": "A revered Hindu cave shrine dedicated to Goddess Vaishno Devi, set in the Trikuta Mountains and reached via a scenic pilgrimage trek. It is among the most visited pilgrimage sites in India.",
        "history": "One of the most visited holy caves in India. The temple is located at an altitude of 5200 ft and is dedicated to the three forms of Shakti: Maha Kali, Maha Lakshmi and Maha Saraswati.",
        "latitude": 33.0300,
        "longitude": 74.9490,
        "image_url": "/static/images/bharat tourism website images79.png,/static/images/bharat tourism website images80.png"
    },
    {
        "name": "Kedarnath Temple",
        "city": "Kedarnath",
        "state": "Uttarakhand",
        "category": "Religious Site",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "Seasonal",
        "description": "An ancient Himalayan shrine dedicated to Lord Shiva, one of the twelve Jyotirlingas, set dramatically against snow-capped peaks at over 3,500 metres and reachable only on foot or by pony.",
        "history": "One of the twelve Jyotirlingas and highest Shiva temple, believed to be originally established by Pandavas and revived by Adi Shankaracharya.",
        "latitude": 30.7352,
        "longitude": 79.0669,
        "image_url": "/static/images/bharat tourism website images81.png,/static/images/bharat tourism website images82.png"
    },
    {
        "name": "Leh Palace & Ladakh",
        "city": "Leh",
        "state": "Ladakh",
        "category": "Natural / Other",
        "entry_fee": 25.0,
        "rating": 4.8,
        "timings": "8:00 AM–5:00 PM",
        "description": "A dramatic high-altitude desert landscape of rugged mountains, Buddhist monasteries and turquoise lakes like Pangong Tso, overlooked by the nine-storey former royal Leh Palace.",
        "history": "Historically part of the Ladakh kingdom. Leh Palace was built by King Sengge Namgyal in the 17th century, resembling the Potala Palace in Tibet.",
        "latitude": 34.1642,
        "longitude": 77.5855,
        "image_url": "/static/images/bharat tourism website images83.png,/static/images/bharat tourism website images84.png"
    },
    {
        "name": "Valley of Flowers",
        "city": "Chamoli",
        "state": "Uttarakhand",
        "category": "Natural / Other",
        "entry_fee": 150.0,
        "rating": 4.8,
        "timings": "7:00 AM–5:00 PM",
        "description": "A UNESCO World Heritage national park in the West Himalayas, blanketed each monsoon with a spectacular carpet of alpine flowers, framed by glaciers, waterfalls and snow peaks.",
        "history": "Discovered by British mountaineer Frank Smythe in 1931; designated a UNESCO World Heritage site in 1988.",
        "latitude": 30.7280,
        "longitude": 79.6053,
        "image_url": "/static/images/bharat tourism website images85.png,/static/images/bharat tourism website images86.png"
    },
    {
        "name": "Kerala Backwaters",
        "city": "Alappuzha",
        "state": "Kerala",
        "category": "Natural / Other",
        "entry_fee": 1000.0,
        "rating": 4.8,
        "timings": "24 hrs",
        "description": "A serene network of lagoons, lakes and canals lined with palm groves, explored aboard traditional houseboats. A signature experience of 'God's Own Country' showcasing rural village life along the water.",
        "history": "Historically developed as a commercial port town by Raja Kesavadas in 1762 for spice export; now a global backwater haven.",
        "latitude": 9.4981,
        "longitude": 76.3388,
        "image_url": "/static/images/bharat tourism website images87.png,/static/images/bharat tourism website images88.png"
    },
    {
        "name": "Rann of Kutch",
        "city": "Kutch",
        "state": "Gujarat",
        "category": "Natural / Other",
        "entry_fee": 100.0,
        "rating": 4.7,
        "timings": "24 hrs",
        "description": "A vast white salt desert that transforms into a shimmering, otherworldly landscape under moonlight, home to the vibrant Rann Utsav festival celebrating Gujarati culture, crafts and music.",
        "history": "Inhabited for thousands of years by Kutchi artisan communities; host to the famous annual cultural festival Rann Utsav.",
        "latitude": 23.7876,
        "longitude": 69.8597,
        "image_url": "/static/images/bharat tourism website images89.png,/static/images/bharat tourism website images90.png"
    },
    {
        "name": "Charminar",
        "city": "Hyderabad",
        "state": "Telangana",
        "category": "Monument",
        "entry_fee": 25.0,
        "rating": 4.6,
        "timings": "9:30 AM–5:30 PM",
        "description": "A 16th-century monument with four grand arches and minarets built by Sultan Muhammad Quli Qutb Shah to commemorate the end of a plague. It remains the symbolic heart of Hyderabad's old city.",
        "history": "Built in 1591 by Sultan Muhammad Quli Qutb Shah to celebrate the eradication of a deadly plague epidemic.",
        "latitude": 17.3616,
        "longitude": 78.4747,
        "image_url": "/static/images/bharat tourism website images91.png,/static/images/bharat tourism website images92.png"
    },
    {
        "name": "Andaman Islands",
        "city": "Port Blair",
        "state": "Andaman & Nicobar",
        "category": "Natural / Other",
        "entry_fee": 30.0,
        "rating": 4.7,
        "timings": "24 hrs",
        "description": "A tropical archipelago in the Bay of Bengal known for pristine white-sand beaches, coral reefs and the historic Cellular Jail, a colonial-era prison turned poignant national memorial.",
        "history": "Inhabited by indigenous tribes for millennia. Visited by Marathas in the 17th century. Later colonised by the British, who built the Cellular Jail in 1906.",
        "latitude": 11.6234,
        "longitude": 92.7265,
        "image_url": "/static/images/bharat tourism website images93.png,/static/images/bharat tourism website images94.png"
    }
]

# Generate dynamic STATES_CITIES structure
STATES_CITIES = {}
for p in PLACES_DATA:
    st = p["state"]
    ct = p["city"]
    if st not in STATES_CITIES:
        STATES_CITIES[st] = []
    if ct not in STATES_CITIES[st]:
        STATES_CITIES[st].append(ct)

# Synthetic review templates
REVIEW_SENTIMENTS = {
    "Positive": [
        "Absolutely stunning place! The architecture and views are marvelous and rich in history. A must visit for everyone.",
        "Beautiful scenery, very peaceful environment. I thoroughly enjoyed my time here with my family.",
        "Incredible experience! Very well maintained and easily accessible. Had a great time exploring.",
        "An absolute gem in India! Explains so much of our rich culture and heritage. Five stars!",
        "Fascinating spot! The guidance was excellent and there's so much to learn and take in.",
        "Outstanding tourist attraction. Highly recommended for couples and families alike.",
        "Lovely weather, neat surroundings, and perfect view. Extremely pleased with this trip."
    ],
    "Neutral": [
        "It was an okay visit. Very crowded on weekends, make sure to plan ahead or arrive early.",
        "The place is fine, but entry ticket queue was quite long. Wear comfortable shoes.",
        "Decent historic and aesthetic value. However, maintenance could be improved in some areas.",
        "Standard tourist spot. Good for a quick stop, but prepare for local weather conditions.",
        "Nice location, but parking facilities are quite far away. Average food choices nearby."
    ],
    "Negative": [
        "Highly disappointed. It was extremely crowded, dirty, and over-priced for tourists.",
        "Waste of time and money. Very poorly managed and crowd control was lacking.",
        "Terrible experience. The crowd control was nonexistent, and guides were unhelpful.",
        "The place was extremely hot with limited facilities. Will not recommend visiting during peak afternoon.",
        "Worst tour ever. Very dirty, plastic bottles everywhere, and extremely noisy."
    ]
}

def generate_csv_dataset(csv_path):
    """Generates the raw CSV dataset used for ML models training."""
    Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
    
    headers = [
        "place_name", "city", "state", "category", "entry_fee", "rating",
        "season", "temp_avg", "humidity", "rainfall",
        "day_of_week", "month", "is_holiday", "crowd_level",
        "review_content", "review_rating", "review_sentiment"
    ]
    
    rows = []
    
    for place in PLACES_DATA:
        macro_category = MACRO_CATEGORY_MAP.get(place["category"], "Heritage")
        
        for season in SEASONS:
            if season == "Summer":
                temp, hum, rain = random.uniform(32, 42), random.uniform(30, 50), random.uniform(0, 30)
            elif season == "Winter":
                temp, hum, rain = random.uniform(10, 24), random.uniform(40, 60), random.uniform(0, 15)
            else: # Monsoon
                temp, hum, rain = random.uniform(25, 30), random.uniform(75, 95), random.uniform(100, 350)
                
            for day in DAYS_OF_WEEK:
                for month in MONTHS:
                    is_holiday = random.choice([True, False]) if day not in ["Saturday", "Sunday"] else True
                    
                    if is_holiday or day in ["Saturday", "Sunday"] or month in ["December", "January", "October"]:
                        crowd = "High" if random.random() > 0.15 else "Medium"
                    elif day in ["Tuesday", "Wednesday", "Thursday"] and month in ["June", "July"]:
                        crowd = "Low" if random.random() > 0.2 else "Medium"
                    else:
                        crowd = random.choice(["Low", "Medium", "High"])
                        
                    sentiment = random.choices(["Positive", "Neutral", "Negative"], weights=[0.6, 0.25, 0.15])[0]
                    review_text = random.choice(REVIEW_SENTIMENTS[sentiment])
                    
                    if sentiment == "Positive":
                        rev_rating = random.randint(4, 5)
                    elif sentiment == "Neutral":
                        rev_rating = random.randint(3, 4)
                    else:
                        rev_rating = random.randint(1, 2)
                        
                    rows.append([
                        place["name"], place["city"], place["state"], macro_category, place["entry_fee"], place["rating"],
                        season, round(temp, 1), round(hum, 1), round(rain, 1),
                        day, month, 1 if is_holiday else 0, crowd,
                        review_text, rev_rating, sentiment
                    ])
                    
    random.shuffle(rows)
    rows = rows[:2000]
    
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
        
    print(f"Generated raw CSV dataset with {len(rows)} records at {csv_path}")


def seed_database():
    """Seeds the database models from static metadata."""
    print("Seeding database...")
    
    # Clear existing data to ensure fresh seeding of all places
    try:
        db.session.query(Review).delete()
        db.session.query(WeatherData).delete()
        db.session.query(CrowdData).delete()
        db.session.query(TouristPlace).delete()
        db.session.query(City).delete()
        db.session.query(State).delete()
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Notice during table reset: {str(e)}")
    
    # 1. Add States & Cities
    state_map = {}
    city_map = {}
    
    for st_name, cities_list in STATES_CITIES.items():
        state = State.query.filter_by(name=st_name).first()
        if not state:
            state = State(name=st_name)
            db.session.add(state)
            db.session.commit()
        state_map[st_name] = state
        
        for ct_name in cities_list:
            city = City.query.filter_by(name=ct_name).first()
            if not city:
                city = City(name=ct_name, state_id=state.id)
                db.session.add(city)
                db.session.commit()
            city_map[ct_name] = city
            
    # 2. Add Tourist Places
    for pl_item in PLACES_DATA:
        target_city = city_map.get(pl_item["city"])
        if not target_city:
            target_state = state_map.get(pl_item["state"])
            if not target_state:
                target_state = State(name=pl_item["state"])
                db.session.add(target_state)
                db.session.commit()
                state_map[pl_item["state"]] = target_state
            target_city = City(name=pl_item["city"], state_id=target_state.id)
            db.session.add(target_city)
            db.session.commit()
            city_map[pl_item["city"]] = target_city

        place = TouristPlace.query.filter_by(name=pl_item["name"]).first()
        if not place:
            place = TouristPlace(
                name=pl_item["name"],
                description=pl_item["description"],
                history=pl_item["history"],
                timings=pl_item["timings"],
                entry_fee=pl_item["entry_fee"],
                category=pl_item["category"],
                rating=pl_item["rating"],
                city_id=target_city.id,
                latitude=pl_item["latitude"],
                longitude=pl_item["longitude"],
                image_url=pl_item["image_url"]
            )
            db.session.add(place)
            db.session.commit()
            
            # 3. Add Weather Profiles
            for season in SEASONS:
                if season == "Summer":
                    temp, hum, rain = random.uniform(32, 42), random.uniform(30, 50), random.uniform(0, 30)
                elif season == "Winter":
                    temp, hum, rain = random.uniform(10, 24), random.uniform(40, 60), random.uniform(0, 15)
                else: # Monsoon
                    temp, hum, rain = random.uniform(25, 30), random.uniform(75, 95), random.uniform(100, 350)
                
                weather = WeatherData(
                    place_id=place.id,
                    season=season,
                    temp_avg=round(temp, 1),
                    humidity=round(hum, 1),
                    rainfall=round(rain, 1)
                )
                db.session.add(weather)
                
            # 4. Add Crowd Profiles
            for day in DAYS_OF_WEEK:
                for month in MONTHS:
                    is_holiday = random.choice([True, False]) if day not in ["Saturday", "Sunday"] else True
                    
                    if is_holiday or day in ["Saturday", "Sunday"] or month in ["December", "January"]:
                        crowd = "High"
                    elif day in ["Tuesday", "Wednesday"] and month in ["June", "July"]:
                        crowd = "Low"
                    else:
                        crowd = "Medium"
                        
                    season = "Winter" if month in ["November", "December", "January", "February"] else ("Monsoon" if month in ["June", "July", "August", "September"] else "Summer")
                    
                    crowd_ent = CrowdData(
                        place_id=place.id,
                        day_of_week=day,
                        month=month,
                        is_holiday=is_holiday,
                        season=season,
                        crowd_level=crowd
                    )
                    db.session.add(crowd_ent)
                    
            # 5. Add Reviews
            for sentiment, rev_texts in REVIEW_SENTIMENTS.items():
                for rev_text in rev_texts:
                    if sentiment == "Positive":
                        rating = random.randint(4, 5)
                        score = random.uniform(0.7, 1.0)
                    elif sentiment == "Neutral":
                        rating = 3
                        score = random.uniform(-0.2, 0.2)
                    else:
                        rating = random.randint(1, 2)
                        score = random.uniform(-1.0, -0.6)
                        
                    review = Review(
                        content=rev_text,
                        rating=rating,
                        sentiment=sentiment,
                        sentiment_score=round(score, 2),
                        user_id=1,
                        place_id=place.id
                    )
                    db.session.add(review)
                    
            db.session.commit()
            
    print("Database seeding completed.")


if __name__ == '__main__':
    app = Flask(__name__)
    app.config.from_object('config.Config')
    db.init_app(app)
    
    csv_out = app.config['RAW_DATA_PATH']
    generate_csv_dataset(csv_out)
    
    with app.app_context():
        db.create_all()
        
        default_user = User.query.filter_by(username='admin').first()
        if not default_user:
            default_user = User(username='admin', email='admin@bharattourism.ai', is_admin=True)
            default_user.set_password('admin123')
            db.session.add(default_user)
            db.session.commit()
            
        seed_database()
