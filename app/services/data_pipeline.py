import os
import random
import csv
import datetime
from pathlib import Path
from flask import Flask
from app.models.models import db, User, State, City, TouristPlace, Review, WeatherData, CrowdData

# Define static dataset for seeding and CSV generation based on 60 Iconic Indian Destinations
STATES_CITIES = {
    "Delhi": ["Delhi", "New Delhi"],
    "Uttar Pradesh": ["Agra", "Varanasi"],
    "Rajasthan": ["Jaipur", "Jaisalmer", "Jodhpur", "Udaipur", "Sawai Madhopur"],
    "Maharashtra": ["Mumbai", "Aurangabad", "Shirdi"],
    "Karnataka": ["Mysuru", "Hampi", "Kodagu", "Shivamogga"],
    "Tamil Nadu": ["Madurai", "Chennai", "Mahabalipuram", "Nilgiris", "Dindigul"],
    "Kerala": ["Idukki", "Alappuzha", "Kochi", "Thekkady", "Munnar", "Alleppey"],
    "Odisha": ["Konark", "Puri", "Odisha", "Chilika"],
    "Assam": ["Guwahati", "Assam", "Kaziranga"],
    "West Bengal": ["Darjeeling", "Kolkata", "WB", "Sundarbans"],
    "Telangana": ["Hyderabad"],
    "Gujarat": ["Kevadia", "Somnath", "Kutch", "Gir"],
    "Punjab": ["Amritsar"],
    "Uttarakhand": ["Nainital", "Rudraprayag", "Chamoli"],
    "Himachal Pradesh": ["Manali", "Shimla"],
    "Ladakh": ["Ladakh", "Leh"],
    "Goa": ["North Goa", "South Goa"]
}

CATEGORIES = ["Heritage", "Nature", "Religious", "Beach", "Wildlife", "Adventure"]
SEASONS = ["Summer", "Winter", "Monsoon"]
DAYS_OF_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# Mapping specific table categories to macro ML categories
MACRO_CATEGORY_MAP = {
    "Historical": "Heritage",
    "Fort": "Heritage",
    "Heritage": "Heritage",
    "Palace": "Heritage",
    "Monument": "Heritage",
    "Memorial": "Heritage",
    "UNESCO": "Heritage",
    "Museum": "Heritage",
    "Ceremony": "Heritage",
    "Spiritual": "Religious",
    "Temple": "Religious",
    "Religious": "Religious",
    "Beach": "Beach",
    "Wildlife": "Wildlife",
    "Adventure": "Adventure",
    "Mountain": "Adventure",
    "Valley": "Adventure",
    "Promenade": "Nature",
    "Hill": "Nature",
    "Waterfall": "Nature",
    "Backwaters": "Nature",
    "Lake": "Nature",
    "Desert": "Nature"
}

PLACES_DATA = [
    # 1-5: Uttar Pradesh
    {
        "name": "Taj Mahal",
        "city": "Agra",
        "state": "Uttar Pradesh",
        "category": "Historical",
        "entry_fee": 50.0,
        "rating": 4.9,
        "timings": "6 AM–6:30 PM",
        "description": "World-famous marble mausoleum. An immense white marble mausoleum built on the bank of the Yamuna River, admired worldwide as a masterpiece of Mughal architecture.",
        "history": "Built between 1631 and 1648 by order of Mughal Emperor Shah Jahan in memory of his favorite wife Mumtaz Mahal. Designated a UNESCO World Heritage Site in 1983.",
        "latitude": 27.1751,
        "longitude": 78.0421,
        "image_url": "https://images.unsplash.com/photo-1564507592333-c60657eea523?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Agra Fort",
        "city": "Agra",
        "state": "Uttar Pradesh",
        "category": "Fort",
        "entry_fee": 50.0,
        "rating": 4.6,
        "timings": "6 AM–6 PM",
        "description": "Massive Mughal fort. A historic fortress in Agra that served as the main residence of the emperors of the Mughal Dynasty until 1648.",
        "history": "Originally built as a brick fort by Rajputs, it was rebuilt in red sandstone by Emperor Akbar in 1565. Houses grand structures like Jahangiri Mahal and Khas Mahal.",
        "latitude": 27.1795,
        "longitude": 78.0211,
        "image_url": "https://images.unsplash.com/photo-1601058334460-705a1b32d20b?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Fatehpur Sikri",
        "city": "Agra",
        "state": "Uttar Pradesh",
        "category": "Heritage",
        "entry_fee": 50.0,
        "rating": 4.5,
        "timings": "Sunrise–Sunset",
        "description": "UNESCO Mughal capital. A fortified ancient city founded by Emperor Akbar, famed for its red sandstone palaces and Buland Darwaza.",
        "history": "Served as the capital of the Mughal Empire from 1571 to 1585. Abandoned due to water shortage, it remains a beautifully preserved ghost city.",
        "latitude": 27.0945,
        "longitude": 77.6679,
        "image_url": "https://images.unsplash.com/photo-1590053303665-27a3721d74eb?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Varanasi Ghats",
        "city": "Varanasi",
        "state": "Uttar Pradesh",
        "category": "Spiritual",
        "entry_fee": 0.0,
        "rating": 4.8,
        "timings": "24 hrs",
        "description": "Sacred Ganga ghats. Riverfront steps leading down to the holy River Ganges, renowned for spiritual rituals, morning boat rides, and evening Ganga Aarti.",
        "history": "Ancient riverbank steps established centuries ago; places like Dashashwamedh and Manikarnika Ghats hold profound religious significance in Hinduism.",
        "latitude": 25.3076,
        "longitude": 83.0083,
        "image_url": "https://images.unsplash.com/photo-1561361513-2d000a50f0dc?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Kashi Vishwanath",
        "city": "Varanasi",
        "state": "Uttar Pradesh",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "3 AM–11 PM",
        "description": "Jyotirlinga temple. One of the most venerated Hindu temples dedicated to Lord Shiva, located on the western bank of the holy Ganges.",
        "history": "One of the twelve sacred Jyotirlingas. Reconstructed several times throughout history; the current structure was built by Ahilyabai Holkar of Indore in 1780.",
        "latitude": 25.3109,
        "longitude": 83.0104,
        "image_url": "https://images.unsplash.com/photo-1606293926075-69a007f4e863?auto=format&fit=crop&w=800&q=80"
    },

    # 6-12: Rajasthan
    {
        "name": "Amber Fort",
        "city": "Jaipur",
        "state": "Rajasthan",
        "category": "Fort",
        "entry_fee": 100.0,
        "rating": 4.8,
        "timings": "8 AM–5:30 PM",
        "description": "Rajput fort. Magnificent hill fort known for its artistic Hindu style elements, sweeping ramparts, and mirror palaces (Sheesh Mahal).",
        "history": "Constructed by Raja Man Singh I in 1592 and expanded by Jai Singh I. Perched atop Amer hill overlooking Maota Lake.",
        "latitude": 26.9855,
        "longitude": 75.8513,
        "image_url": "https://images.unsplash.com/photo-1599661046289-e31897846e41?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Hawa Mahal",
        "city": "Jaipur",
        "state": "Rajasthan",
        "category": "Palace",
        "entry_fee": 50.0,
        "rating": 4.6,
        "timings": "9 AM–5 PM",
        "description": "Palace of Winds. Iconic five-story pink sandstone palace constructed with 953 intricate small windows (jharokhas).",
        "history": "Built in 1799 by Maharaja Sawai Pratap Singh. Designed by Lal Chand Ustad in the shape of Lord Krishna's crown to allow royal women to observe street life.",
        "latitude": 26.9239,
        "longitude": 75.8267,
        "image_url": "https://images.unsplash.com/photo-1603262110263-fb0112e7cc33?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "City Palace",
        "city": "Jaipur",
        "state": "Rajasthan",
        "category": "Palace",
        "entry_fee": 300.0,
        "rating": 4.7,
        "timings": "9:30–5",
        "description": "Royal museum. An imposing royal complex displaying a blend of Rajasthani and Mughal architecture, containing courtyards, gardens, and museums.",
        "history": "Established alongside Jaipur city in 1727 by Maharaja Sawai Jai Singh II. Remains the residence of the Jaipur royal family.",
        "latitude": 26.9258,
        "longitude": 75.8237,
        "image_url": "https://images.unsplash.com/photo-1590050752117-238cb0612b1b?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Jaisalmer Fort",
        "city": "Jaisalmer",
        "state": "Rajasthan",
        "category": "Fort",
        "entry_fee": 50.0,
        "rating": 4.7,
        "timings": "9 AM–6 PM",
        "description": "Living golden fort. A massive desert citadel constructed from golden sandstone, sheltering thousands of residents, bazaars, and ancient Jain temples.",
        "history": "Built in 1156 AD by Rawal Jaisal. Standing in the Thar Desert, it is one of the few fully functional living forts in the world.",
        "latitude": 26.9128,
        "longitude": 70.9130,
        "image_url": "https://images.unsplash.com/photo-1504198453319-5ce911bafcde?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Mehrangarh",
        "city": "Jodhpur",
        "state": "Rajasthan",
        "category": "Fort",
        "entry_fee": 150.0,
        "rating": 4.9,
        "timings": "9 AM–5 PM",
        "description": "Large hill fort. One of India's largest forts, towering 410 feet above Jodhpur with imposing thick walls and intricate palaces inside.",
        "history": "Founded around 1459 by Rao Jodha. Houses a world-class museum showcasing palanquins, royal cradles, armory, and heritage artifacts.",
        "latitude": 26.2978,
        "longitude": 73.0184,
        "image_url": "https://images.unsplash.com/photo-1588083949439-d3a3d5320e8b?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Udaipur City Palace",
        "city": "Udaipur",
        "state": "Rajasthan",
        "category": "Palace",
        "entry_fee": 300.0,
        "rating": 4.8,
        "timings": "9:30–5:30",
        "description": "Lake palace complex. A monumental architectural marvel built on the east bank of Lake Pichola, offering panoramic lake views.",
        "history": "Built over a period of nearly 400 years starting in 1559 by Maharana Udai Singh II of the Mewar dynasty.",
        "latitude": 24.5764,
        "longitude": 73.6835,
        "image_url": "https://images.unsplash.com/photo-1615836245337-f5b9b2303f10?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Ranthambore",
        "city": "Sawai Madhopur",
        "state": "Rajasthan",
        "category": "Wildlife",
        "entry_fee": 1200.0,
        "rating": 4.6,
        "timings": "Safari",
        "description": "Tiger reserve. Renowned national park famous for Bengal tiger sightings amidst historic ruins and dry deciduous forests.",
        "history": "Former hunting grounds of the Maharajas of Jaipur, declared a game sanctuary in 1955 and incorporated into Project Tiger in 1973.",
        "latitude": 26.0173,
        "longitude": 76.5026,
        "image_url": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80"
    },

    # 13-17: Delhi
    {
        "name": "Red Fort",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Heritage",
        "entry_fee": 35.0,
        "rating": 4.5,
        "timings": "9:30–4:30",
        "description": "UNESCO fort. Historic red sandstone fortress that served as the main seat of Mughal power in Delhi for nearly two centuries.",
        "history": "Built by Emperor Shah Jahan in 1638 when he decided to shift his capital from Agra to Delhi. Site of annual Independence Day celebrations.",
        "latitude": 28.6562,
        "longitude": 77.2410,
        "image_url": "https://images.unsplash.com/photo-1585135497273-1a86b09fe70e?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Qutub Minar",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Monument",
        "entry_fee": 35.0,
        "rating": 4.6,
        "timings": "7–5",
        "description": "Brick minaret. A 73-meter tall spiraling minaret made of red sandstone and marble, surrounded by ancient ruins and iron pillar.",
        "history": "Initiated by Qutb-ud-din Aibak in 1192 and completed by Iltutmish. Designated as a UNESCO World Heritage site.",
        "latitude": 28.5244,
        "longitude": 77.1855,
        "image_url": "https://images.unsplash.com/photo-1626082927389-6cd097cdc6ec?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Humayun's Tomb",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Monument",
        "entry_fee": 40.0,
        "rating": 4.7,
        "timings": "6–6",
        "description": "Mughal tomb. A magnificent garden-tomb structure that inspired the design of the Taj Mahal.",
        "history": "Commissioned by Humayun's chief consort Bega Begum in 1558. Designed by Persian architects Mirak Mirza Ghiyas and his son.",
        "latitude": 28.5893,
        "longitude": 77.2507,
        "image_url": "https://images.unsplash.com/photo-1597040663342-45b6af7bd2f0?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "India Gate",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Memorial",
        "entry_fee": 0.0,
        "rating": 4.7,
        "timings": "24 hrs",
        "description": "War memorial. A prominent 42-meter high triumphal arch dedicated to Indian soldiers who lost their lives in World War I.",
        "history": "Designed by Sir Edwin Lutyens and unveiled in 1931. Features the eternal flame (Amar Jawan Jyoti) beneath its arch.",
        "latitude": 28.6129,
        "longitude": 77.2295,
        "image_url": "https://images.unsplash.com/photo-1587474260584-136574528ed5?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Lotus Temple",
        "city": "Delhi",
        "state": "Delhi",
        "category": "Religious",
        "entry_fee": 0.0,
        "rating": 4.6,
        "timings": "9–5",
        "description": "Bahá'í temple. A striking modern architectural icon shaped like a floating white lotus flower, open to people of all faiths.",
        "history": "Dedicated in December 1986. Designed by Iranian-Canadian architect Fariborz Sahba, constructed with 27 free-standing marble petals.",
        "latitude": 28.5535,
        "longitude": 77.2588,
        "image_url": "https://images.unsplash.com/photo-1595240940562-b94f69904ee2?auto=format&fit=crop&w=800&q=80"
    },

    # 18-22: Maharashtra
    {
        "name": "Gateway of India",
        "city": "Mumbai",
        "state": "Maharashtra",
        "category": "Monument",
        "entry_fee": 0.0,
        "rating": 4.6,
        "timings": "24 hrs",
        "description": "Waterfront arch. An iconic basalt arch monument built on the waterfront in South Mumbai overlooking the Arabian Sea.",
        "history": "Erected to commemorate the landing of King George V and Queen Mary at Apollo Bunder in 1911. Completed in 1924.",
        "latitude": 18.9220,
        "longitude": 72.8347,
        "image_url": "https://images.unsplash.com/photo-1566552881560-0be862a7c445?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Marine Drive",
        "city": "Mumbai",
        "state": "Maharashtra",
        "category": "Promenade",
        "entry_fee": 0.0,
        "rating": 4.8,
        "timings": "24 hrs",
        "description": "Sea-facing boulevard. A picturesque 3.6-km C-shaped promenade along the coast of South Mumbai, famously called Queen's Necklace.",
        "history": "Constructed in the 1920s and 1930s on reclaimed land. Its streetlights resemble a pearl string when viewed at night.",
        "latitude": 18.9430,
        "longitude": 72.8227,
        "image_url": "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Ajanta Caves",
        "city": "Aurangabad",
        "state": "Maharashtra",
        "category": "UNESCO",
        "entry_fee": 40.0,
        "rating": 4.8,
        "timings": "9–5",
        "description": "Buddhist caves. Rock-cut cave monuments featuring ancient murals and sculptures reflecting Jataka tales and Buddhist lore.",
        "history": "Dates from 2nd century BCE to 480 CE. Rediscovered in 1819 by British officer John Smith during a tiger hunting expedition.",
        "latitude": 20.5519,
        "longitude": 75.7033,
        "image_url": "https://images.unsplash.com/photo-1590053303665-27a3721d74eb?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Ellora Caves",
        "city": "Aurangabad",
        "state": "Maharashtra",
        "category": "UNESCO",
        "entry_fee": 40.0,
        "rating": 4.9,
        "timings": "6–6",
        "description": "Rock-cut caves. Ancient rock-cut cave complex including Hindu, Buddhist, and Jain monuments, starring Kailash Temple (Cave 16).",
        "history": "Constructed between the 6th and 10th centuries CE under Rashtrakuta and Yadava dynasties. Kailash Temple is carved out of a single monolithic rock.",
        "latitude": 20.0268,
        "longitude": 75.1779,
        "image_url": "https://images.unsplash.com/photo-1609949279531-cf48d64bed89?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Shirdi",
        "city": "Shirdi",
        "state": "Maharashtra",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.7,
        "timings": "4–11",
        "description": "Sai Baba shrine. Sacred spiritual center dedicated to the 19th-century saint Shirdi Sai Baba, attracting millions of pilgrims annually.",
        "history": "Sai Baba arrived in Shirdi in the mid-19th century and lived here until his Samadhi in 1918, preaching unity of all religions.",
        "latitude": 19.7645,
        "longitude": 74.4762,
        "image_url": "https://images.unsplash.com/photo-1621847468516-1ed5d0df56fe?auto=format&fit=crop&w=800&q=80"
    },

    # 23-26: Karnataka
    {
        "name": "Mysore Palace",
        "city": "Mysuru",
        "state": "Karnataka",
        "category": "Palace",
        "entry_fee": 100.0,
        "rating": 4.8,
        "timings": "10–5:30",
        "description": "Royal palace. An opulent Indo-Saracenic palace featuring vaulted arches, marble domes, and vibrant illumination during Dussehra.",
        "history": "Official residence of the Wadiyar dynasty who ruled Mysore. Rebuilt in 1912 after the wooden old palace burnt down during a wedding.",
        "latitude": 12.3052,
        "longitude": 76.6552,
        "image_url": "https://images.unsplash.com/photo-1600100395721-43a28d600393?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Hampi",
        "city": "Hampi",
        "state": "Karnataka",
        "category": "UNESCO",
        "entry_fee": 40.0,
        "rating": 4.9,
        "timings": "Sunrise–Sunset",
        "description": "Ancient ruins. Vast open-air museum of granite boulders, majestic temples, royal pavilions, and ruins of Vijayanagara empire.",
        "history": "Capital of the Vijayanagara Empire in the 14th century. Conquered and left in ruins in 1565 after the Battle of Talikota.",
        "latitude": 15.3350,
        "longitude": 76.4600,
        "image_url": "https://images.unsplash.com/photo-1600100395721-43a28d600393?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Coorg",
        "city": "Kodagu",
        "state": "Karnataka",
        "category": "Hill",
        "entry_fee": 0.0,
        "rating": 4.6,
        "timings": "24 hrs",
        "description": "Coffee hills. Scenic hill destination known for vast coffee plantations, spice gardens, misty waterfalls, and Kodava culture.",
        "history": "Historically ruled by the Haleri dynasty. Known as the 'Scotland of India' due to its lush green undulating terrain.",
        "latitude": 12.4244,
        "longitude": 75.7382,
        "image_url": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Jog Falls",
        "city": "Shivamogga",
        "state": "Karnataka",
        "category": "Waterfall",
        "entry_fee": 20.0,
        "rating": 4.5,
        "timings": "8–6",
        "description": "Tall waterfall. The second-tallest plunge waterfall in India, created by the Sharavathi River cascading down 253 meters in four drops.",
        "history": "Formed by four distinct cascades named Raja, Rani, Roarer, and Rocket. Best viewed during peak monsoon season.",
        "latitude": 14.2274,
        "longitude": 74.8115,
        "image_url": "https://images.unsplash.com/photo-1589308078059-be1415eab4c3?auto=format&fit=crop&w=800&q=80"
    },

    # 27-31: Tamil Nadu
    {
        "name": "Meenakshi Temple",
        "city": "Madurai",
        "state": "Tamil Nadu",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "5–9:30",
        "description": "Dravidian temple. Historical Hindu temple complex adorned with 14 towering gopurams decorated with thousands of colorful mythological figures.",
        "history": "Dedicated to Goddess Meenakshi (Parvati) and Sundareswarar (Shiva). Rebuilt in its current form in the 16th–17th centuries by Nayak rulers.",
        "latitude": 9.9195,
        "longitude": 78.1193,
        "image_url": "https://images.unsplash.com/photo-1609949279531-cf48d64bed89?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Marina Beach",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "category": "Beach",
        "entry_fee": 0.0,
        "rating": 4.4,
        "timings": "24 hrs",
        "description": "Urban beach. A natural urban beach along the Bay of Bengal, stretching 13 km as one of the longest natural urban beaches globally.",
        "history": "Promoted and developed as a promenade by Governor Mountstuart Elphinstone Grant Duff in the early 1880s.",
        "latitude": 13.0499,
        "longitude": 80.2824,
        "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Shore Temple",
        "city": "Mahabalipuram",
        "state": "Tamil Nadu",
        "category": "UNESCO",
        "entry_fee": 40.0,
        "rating": 4.7,
        "timings": "6–6",
        "description": "8th-century temple. A structural granite temple overlooking the Bay of Bengal, built during the Pallava dynasty.",
        "history": "Constructed under King Narasimhavarman II in 700–728 AD. One of the oldest structural stone temples of Southern India.",
        "latitude": 12.6160,
        "longitude": 80.1983,
        "image_url": "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Ooty",
        "city": "Nilgiris",
        "state": "Tamil Nadu",
        "category": "Hill",
        "entry_fee": 0.0,
        "rating": 4.6,
        "timings": "24 hrs",
        "description": "Hill station. Popular hill station nestled in Nilgiri Hills, renowned for botanical gardens, tea estates, and toy train ride.",
        "history": "Founded in the 19th century as a summer resort for British officials of the Madras Presidency.",
        "latitude": 11.4102,
        "longitude": 76.6950,
        "image_url": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Kodaikanal",
        "city": "Dindigul",
        "state": "Tamil Nadu",
        "category": "Hill",
        "entry_fee": 0.0,
        "rating": 4.7,
        "timings": "24 hrs",
        "description": "Lake town. Picturesque hill station established around a star-shaped man-made lake surrounded by dense pine forests.",
        "history": "Established in 1845 by American Christian missionaries and British bureaucrats escaping tropical heat.",
        "latitude": 10.2381,
        "longitude": 77.4892,
        "image_url": "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=800&q=80"
    },

    # 32-35: Kerala
    {
        "name": "Munnar",
        "city": "Idukki",
        "state": "Kerala",
        "category": "Hill",
        "entry_fee": 0.0,
        "rating": 4.8,
        "timings": "24 hrs",
        "description": "Tea gardens. Hill town surrounded by rolling green hill slopes carpeted with tea plantations and home to endangered Nilgiri Tahr.",
        "history": "Developed as a tea plantation center by British tea estates in late 19th century; retains colonial plantation houses.",
        "latitude": 10.0889,
        "longitude": 77.0595,
        "image_url": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Alleppey",
        "city": "Alappuzha",
        "state": "Kerala",
        "category": "Backwaters",
        "entry_fee": 1000.0,
        "rating": 4.8,
        "timings": "24 hrs",
        "description": "Houseboats. Famous network of tranquil backwater canals, palm-fringed lagoons, and traditional Kettuvallam luxury houseboats.",
        "history": "Historically developed as a commercial port town by Raja Kesavadas in 1762 for spice export; now a global backwater haven.",
        "latitude": 9.4981,
        "longitude": 76.3388,
        "image_url": "https://images.unsplash.com/photo-1582201942988-13e60e4556ee?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Fort Kochi",
        "city": "Kochi",
        "state": "Kerala",
        "category": "Heritage",
        "entry_fee": 0.0,
        "rating": 4.5,
        "timings": "24 hrs",
        "description": "Colonial area. Charming seaside district showcasing Portuguese, Dutch, and British architecture alongside iconic Chinese fishing nets.",
        "history": "Granted to Portuguese explorer Afonso de Albuquerque in 1503; contains St. Francis Church, where Vasco da Gama was buried.",
        "latitude": 9.9658,
        "longitude": 76.2421,
        "image_url": "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Periyar",
        "city": "Thekkady",
        "state": "Kerala",
        "category": "Wildlife",
        "entry_fee": 45.0,
        "rating": 4.6,
        "timings": "6–6",
        "description": "Tiger reserve. Wildlife sanctuary set around an artificial lake, protecting wild Asian elephants, tigers, and rare flora.",
        "history": "Formed in 1934 as Nellikkampatty Game Sanctuary by the Maharajah of Travancore; became a Project Tiger Reserve in 1978.",
        "latitude": 9.4679,
        "longitude": 77.1428,
        "image_url": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80"
    },

    # 36-38: Odisha
    {
        "name": "Konark Sun Temple",
        "city": "Konark",
        "state": "Odisha",
        "category": "UNESCO",
        "entry_fee": 40.0,
        "rating": 4.8,
        "timings": "6–8",
        "description": "Sun temple. A 13th-century architectural marvel shaped like a giant stone chariot with 12 pairs of carved wheels pulled by 7 horses.",
        "history": "Built by King Narasimhadeva I of the Eastern Ganga Dynasty around 1250 CE to honor Surya, the Sun God.",
        "latitude": 19.8876,
        "longitude": 86.0945,
        "image_url": "https://images.unsplash.com/photo-1609949279531-cf48d64bed89?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Jagannath Temple",
        "city": "Puri",
        "state": "Odisha",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "5–10",
        "description": "Char Dham. A major Hindu temple dedicated to Lord Jagannath, famous for its annual grand Rath Yatra (Chariot Festival).",
        "history": "Constructed in the 12th century by King Anantavarman Chodaganga Deva. One of the holy Char Dham pilgrimage sites for Hindus.",
        "latitude": 19.8135,
        "longitude": 85.8312,
        "image_url": "https://images.unsplash.com/photo-1606293926075-69a007f4e863?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Chilika Lake",
        "city": "Chilika",
        "state": "Odisha",
        "category": "Lake",
        "entry_fee": 200.0,
        "rating": 4.6,
        "timings": "24 hrs",
        "description": "Brackish lagoon. Asia's largest brackish water lagoon, hosting thousands of migratory birds and rare Irrawaddy dolphins.",
        "history": "Designated as the first Indian wetland of international importance under the Ramsar Convention in 1981.",
        "latitude": 19.7214,
        "longitude": 85.3218,
        "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80"
    },

    # 39-40: Assam
    {
        "name": "Kaziranga",
        "city": "Kaziranga",
        "state": "Assam",
        "category": "Wildlife",
        "entry_fee": 100.0,
        "rating": 4.8,
        "timings": "Safari",
        "description": "Rhino reserve. World Heritage sanctuary sheltering two-thirds of the world's great one-horned rhinoceroses.",
        "history": "Established as a reserved forest in 1905 through efforts of Mary Curzon; declared a National Park in 1974.",
        "latitude": 26.5775,
        "longitude": 93.1711,
        "image_url": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Kamakhya",
        "city": "Guwahati",
        "state": "Assam",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.7,
        "timings": "5:30–10",
        "description": "Shakti Peetha. Venerated ancient hill temple dedicated to Goddess Kamakhya, celebrated for its tantric traditions and Ambubachi Mela.",
        "history": "One of the oldest of the 51 Shakti Peethas. Rebuilt in 1565 by King Naranarayana of the Koch dynasty.",
        "latitude": 26.1664,
        "longitude": 91.7051,
        "image_url": "https://images.unsplash.com/photo-1606293926075-69a007f4e863?auto=format&fit=crop&w=800&q=80"
    },

    # 41-43: West Bengal
    {
        "name": "Darjeeling Toy Train",
        "city": "Darjeeling",
        "state": "West Bengal",
        "category": "Heritage",
        "entry_fee": 50.0,
        "rating": 4.7,
        "timings": "Daily",
        "description": "UNESCO railway. A two-foot narrow-gauge mountain railway offering scenic rides across misty tea hills and loops like Batasia.",
        "history": "Built between 1879 and 1881 by the British; designated a UNESCO World Heritage Mountain Railway site in 1999.",
        "latitude": 27.0410,
        "longitude": 88.2663,
        "image_url": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Victoria Memorial",
        "city": "Kolkata",
        "state": "West Bengal",
        "category": "Museum",
        "entry_fee": 30.0,
        "rating": 4.7,
        "timings": "10–5",
        "description": "Marble memorial. Grand white Makrana marble monument and museum set amidst sprawling lawns, built to commemorate Queen Victoria.",
        "history": "Conceived by Lord Curzon and designed by Sir William Emerson. Built between 1906 and 1921.",
        "latitude": 22.5448,
        "longitude": 88.3426,
        "image_url": "https://images.unsplash.com/photo-1558431382-27e303142255?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Sundarbans",
        "city": "Sundarbans",
        "state": "West Bengal",
        "category": "Wildlife",
        "entry_fee": 60.0,
        "rating": 4.6,
        "timings": "Day",
        "description": "Mangroves. The world's largest contiguous mangrove forest, famous for its wild Royal Bengal Tigers adapted to swimming.",
        "history": "Declared a UNESCO World Heritage Site in 1987 and a Biosphere Reserve. Formed by the delta of Ganga, Brahmaputra and Meghna rivers.",
        "latitude": 21.9497,
        "longitude": 88.9007,
        "image_url": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80"
    },

    # 44-45: Telangana
    {
        "name": "Charminar",
        "city": "Hyderabad",
        "state": "Telangana",
        "category": "Monument",
        "entry_fee": 25.0,
        "rating": 4.6,
        "timings": "9:30–5:30",
        "description": "Historic monument. Landmark square mosque built with four grand arches and 56-meter high soaring minarets in Old Hyderabad.",
        "history": "Built in 1591 by Sultan Muhammad Quli Qutb Shah to celebrate the eradication of a deadly plague epidemic.",
        "latitude": 17.3616,
        "longitude": 78.4747,
        "image_url": "https://images.unsplash.com/photo-1605649487212-47bdab064df7?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Golconda Fort",
        "city": "Hyderabad",
        "state": "Telangana",
        "category": "Fort",
        "entry_fee": 25.0,
        "rating": 4.7,
        "timings": "9–5:30",
        "description": "Historic fort. Impressive medieval fortress famed for its acoustic engineering, royal palaces, and historic diamond mines nearby.",
        "history": "Originally built by Kakatiya rulers, later expanded by the Qutb Shahi dynasty who made it their capital in the 16th century.",
        "latitude": 17.3833,
        "longitude": 78.4011,
        "image_url": "https://images.unsplash.com/photo-1601058334460-705a1b32d20b?auto=format&fit=crop&w=800&q=80"
    },

    # 46-49: Gujarat
    {
        "name": "Statue of Unity",
        "city": "Kevadia",
        "state": "Gujarat",
        "category": "Monument",
        "entry_fee": 150.0,
        "rating": 4.8,
        "timings": "8–6",
        "description": "Tallest statue. World's tallest statue measuring 182 meters, depicting Sardar Vallabhbhai Patel overlooking Narmada Dam.",
        "history": "Inaugurated on October 31, 2018, by Prime Minister Narendra Modi to commemorate India's 'Iron Man' who united 565 princely states.",
        "latitude": 21.8380,
        "longitude": 73.7191,
        "image_url": "https://images.unsplash.com/photo-1597040663342-45b6af7bd2f0?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Somnath",
        "city": "Somnath",
        "state": "Gujarat",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.8,
        "timings": "6–10",
        "description": "Jyotirlinga. Sacred coastal temple considered the first among the twelve holy Jyotirlinga shrines of Lord Shiva.",
        "history": "Ancient temple rebuilt several times following historical destructions; current Solanki-style structure was reconstructed in 1951.",
        "latitude": 20.8880,
        "longitude": 70.4012,
        "image_url": "https://images.unsplash.com/photo-1606293926075-69a007f4e863?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Rann of Kutch",
        "city": "Kutch",
        "state": "Gujarat",
        "category": "Desert",
        "entry_fee": 100.0,
        "rating": 4.7,
        "timings": "24 hrs",
        "description": "White desert. Vast salt marsh in the Thar Desert that transforms into an ethereal glowing white expanse under full moon nights.",
        "history": "Inhabited for thousands of years by Kutchi artisan communities; host to the famous annual cultural festival Rann Utsav.",
        "latitude": 23.7876,
        "longitude": 69.8597,
        "image_url": "https://images.unsplash.com/photo-1509316975850-ff9c5deb0cd9?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Gir National Park",
        "city": "Gir",
        "state": "Gujarat",
        "category": "Wildlife",
        "entry_fee": 150.0,
        "rating": 4.7,
        "timings": "Safari",
        "description": "Asiatic lions. The sole remaining natural habitat of the endangered Asiatic lions in the wild, comprising rugged deciduous hills.",
        "history": "Protected status established in 1965 by the Nawab of Junagadh to save lions from extinction due to royal hunting.",
        "latitude": 21.1243,
        "longitude": 70.8242,
        "image_url": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80"
    },

    # 50-51: Punjab
    {
        "name": "Golden Temple",
        "city": "Amritsar",
        "state": "Punjab",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "24 hrs",
        "description": "Sikh shrine. The spiritual heart of Sikhism (Sri Harmandir Sahib), gilded in gold leaf and surrounded by Amrit Sarovar holy pool.",
        "history": "Founded in 1577 by Guru Ram Das. Gold gilding was added by Maharaja Ranjit Singh in 1830. Operates world's largest free community kitchen (Langar).",
        "latitude": 31.6200,
        "longitude": 74.8765,
        "image_url": "https://images.unsplash.com/photo-1514222709107-a180c68d72b4?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Wagah Border",
        "city": "Amritsar",
        "state": "Punjab",
        "category": "Ceremony",
        "entry_fee": 0.0,
        "rating": 4.7,
        "timings": "4 PM",
        "description": "Retreat ceremony. Military border outpost famous for the daily ceremonial retreat ceremony performed by BSF and Pakistan Rangers.",
        "history": "Established along the Radcliffe Line following the Partition of India in 1947; military parade tradition started in 1959.",
        "latitude": 31.6042,
        "longitude": 74.5728,
        "image_url": "https://images.unsplash.com/photo-1587474260584-136574528ed5?auto=format&fit=crop&w=800&q=80"
    },

    # 52-55: Uttarakhand
    {
        "name": "Nainital",
        "city": "Nainital",
        "state": "Uttarakhand",
        "category": "Lake",
        "entry_fee": 150.0,
        "rating": 4.6,
        "timings": "24 hrs",
        "description": "Hill lake. Charming resort town centered around Naini Lake, enveloped by lush green mountains and bustling Mall Road.",
        "history": "Discovered as a hill getaway by British sugar merchant P. Barron in 1841. According to mythology, Naini lake is where Goddess Sati's eye fell.",
        "latitude": 29.3919,
        "longitude": 79.4542,
        "image_url": "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Kedarnath",
        "city": "Rudraprayag",
        "state": "Uttarakhand",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "Seasonal",
        "description": "Jyotirlinga. Sacred high-altitude Himalayan temple located near the Mandakini river, surrounded by snow-capped peaks.",
        "history": "One of the twelve Jyotirlingas and highest Shiva temple, believed to be originally established by Pandavas and revived by Adi Shankaracharya.",
        "latitude": 30.7352,
        "longitude": 79.0669,
        "image_url": "https://images.unsplash.com/photo-1626082927389-6cd097cdc6ec?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Badrinath",
        "city": "Chamoli",
        "state": "Uttarakhand",
        "category": "Temple",
        "entry_fee": 0.0,
        "rating": 4.9,
        "timings": "Seasonal",
        "description": "Char Dham. Venerated temple dedicated to Lord Vishnu situated along Alaknanda river, framed by Nar and Narayana mountain ranges.",
        "history": "Established by Adi Shankaracharya in the 8th century; fundamental destination of both the Chota Char Dham and main Char Dham circuits.",
        "latitude": 30.7433,
        "longitude": 79.4938,
        "image_url": "https://images.unsplash.com/photo-1606293926075-69a007f4e863?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Valley of Flowers",
        "city": "Chamoli",
        "state": "Uttarakhand",
        "category": "UNESCO",
        "entry_fee": 150.0,
        "rating": 4.8,
        "timings": "7–5",
        "description": "Alpine flowers. A high-altitude Himalayan valley celebrated for meadows of endemic alpine blooms and rare flora.",
        "history": "Discovered by British mountaineer Frank Smythe in 1931; designated a UNESCO World Heritage site in 1988.",
        "latitude": 30.7280,
        "longitude": 79.6053,
        "image_url": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80"
    },

    # 56-58: Himachal Pradesh (HP)
    {
        "name": "Rohtang Pass",
        "city": "Manali",
        "state": "Himachal Pradesh",
        "category": "Mountain",
        "entry_fee": 550.0,
        "rating": 4.7,
        "timings": "Seasonal",
        "description": "Snow pass. High mountain pass on the Pir Panjal Range connecting Kullu Valley with Lahaul and Spiti Valleys, offering snow adventure.",
        "history": "Ancient trade route connecting regional Himalayan valleys. Retains high popularity for snow sports and scenic mountain driving.",
        "latitude": 32.3716,
        "longitude": 77.2466,
        "image_url": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Shimla Mall Road",
        "city": "Shimla",
        "state": "Himachal Pradesh",
        "category": "Hill",
        "entry_fee": 0.0,
        "rating": 4.5,
        "timings": "24 hrs",
        "description": "Shopping street. Bustling pedestrian avenue featuring colonial architecture, cafes, shops, Scandal Point, and Gaiety Theatre.",
        "history": "Constructed during British rule when Shimla was declared the summer capital of British India in 1864.",
        "latitude": 31.1048,
        "longitude": 77.1734,
        "image_url": "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Solang Valley",
        "city": "Manali",
        "state": "Himachal Pradesh",
        "category": "Adventure",
        "entry_fee": 500.0,
        "rating": 4.6,
        "timings": "24 hrs",
        "description": "Adventure sports. High-altitude valley near Manali famous for thrills like paragliding, zorbing, skiing, and cable car rides.",
        "history": "Evolved from a peaceful pastoral valley into northern India's premier adventure sports destination.",
        "latitude": 32.3167,
        "longitude": 77.1583,
        "image_url": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?auto=format&fit=crop&w=800&q=80"
    },

    # 59-60: Ladakh
    {
        "name": "Pangong Lake",
        "city": "Ladakh",
        "state": "Ladakh",
        "category": "Lake",
        "entry_fee": 400.0,
        "rating": 4.9,
        "timings": "24 hrs",
        "description": "High altitude lake. Endorheic lake extending from India to Tibet at 14,270 ft, famous for changing shades of blue.",
        "history": "Formed naturally in trans-Himalayan high plateau; filmed in iconic movies like '3 Idiots'.",
        "latitude": 33.7595,
        "longitude": 78.6674,
        "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80"
    },
    {
        "name": "Nubra Valley",
        "city": "Ladakh",
        "state": "Ladakh",
        "category": "Valley",
        "entry_fee": 400.0,
        "rating": 4.8,
        "timings": "24 hrs",
        "description": "Sand dunes. High-altitude cold desert valley famous for double-humped Bactrian camel safaris and Diskit Monastery.",
        "history": "Historically part of the ancient Silk Route connecting Tibet to Turkestan via Karakoram Pass.",
        "latitude": 34.5539,
        "longitude": 77.5673,
        "image_url": "https://images.unsplash.com/photo-1509316975850-ff9c5deb0cd9?auto=format&fit=crop&w=800&q=80"
    }
]

# Generate synthetic reviews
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
        # Map specific table category to one of 6 primary ML categories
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
    
    # Clear existing data to ensure fresh seeding of all 60 iconic places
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
        # Resolve city reference cleanly
        target_city = city_map.get(pl_item["city"])
        if not target_city:
            # Fallback to creating city if missing
            target_state = state_map.get(pl_item["state"])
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
