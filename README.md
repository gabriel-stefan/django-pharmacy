# Online Pharmacy Store 

An online pharmacy store built with Django.  


## Screenshots

### Home Page
![Home Page](https://res.cloudinary.com/dvcvu7whi/image/upload/v1757418125/farmacie1_qw7ts4.jpg)

### Cart Page
![Cart Page](https://res.cloudinary.com/dvcvu7whi/image/upload/v1757418125/farmacie2_ofwlmn.jpg)


## Features

### User & Authentication
- Registration with email verification and activation link  
- Profile page with session-stored data, password change, and “Remember me” login  

### Shopping Cart & Orders
- Add products to cart with quantity selection and stock check    
- Place orders, save order details, generate PDF invoices, email invoices  

### Products
- Browse products by category with detailed views  
- Filter, search, and paginate product listings  

### Promotions & Messaging
- Promotions system based on product views and categories  
- Contact form with validations (age, email match, signature, word count)  
- Save messages as JSON files and send newsletters  

### Admin Panel
- CRUD operations for all models with search fields and filters    
- User groups and permissions for product management  

### Security & Logging
- Logging for all levels (DEBUG, INFO, WARNING, ERROR, CRITICAL)  
- Email alerts for failed logins, suspicious registrations, and errors  


## Tech Stack

- **Backend**: Django (Python)  
- **Frontend**: Django Templates (HTML, CSS)  
- **Database**: SQLite (default, can be switched to PostgreSQL/MySQL)  
- **Authentication**: Django built-in auth system  
- **Email**: Django Email Backend (SMTP)  

## About

Made by Gabriel Stefan for the course Web Application Development at the University of Bucharest.
