\# ☕ SLOWBREW — Good things take time.



I wanted to build something that brings together two things I enjoy working on: \*\*building applications and understanding data.\*\*



That's how SLOWBREW started.



SLOWBREW is a coffee business platform with a customer-facing storefront and an analytics dashboard for the business owner. The idea is simple: customers should have a smooth shopping experience, while the person running the business should have a clear picture of what's happening behind the scenes.



\## A little about the project



The platform is designed around a coffee business that operates both online and through physical café sales.



Here's what I've built so far:



\*\*☕ The Storefront\*\*

\- A coffee shop website with a warm, minimal design.

\- Product browsing, categories, sorting, and product details.

\- A shopping cart with quantity controls.

\- Products fetched directly from the backend instead of being hardcoded into the frontend.



\*\*📊 The Owner Dashboard\*\*

\- Sales and revenue analysis using historical coffee shop data.

\- Product and category performance.

\- Store performance and sales trends.

\- A live view of SLOWBREW orders, customers, and inventory.

\- Interactive charts and business insights.



\*\*⚙️ Behind the scenes\*\*

\- FastAPI handles the backend and REST APIs.

\- SQLite stores products, customers, orders, and order items.

\- Inventory is updated when orders are created through the backend API.

\- Streamlit and Plotly power the analytics dashboard.



\## What I used



| Technology | Purpose |

|---|---|

| React.js | Frontend |

| JavaScript \& CSS | Website functionality and styling |

| Python | Backend and data analysis |

| FastAPI | REST APIs |

| SQLite \& SQLAlchemy | Database management |

| Pandas | Data analysis |

| Streamlit | Analytics dashboard |

| Plotly | Interactive visualizations |

| Axios | Frontend API communication |



\## Getting it running



You'll need Python and Node.js installed.



\*\*1. Clone the project\*\*



```bash

git clone https://github.com/Shloka-123/SLOWBREW.git

cd SLOWBREW

```



\*\*2. Set up Python\*\*



```powershell

python -m venv analytics-env

.\\analytics-env\\Scripts\\Activate.ps1

pip install fastapi uvicorn sqlalchemy pandas streamlit plotly openpyxl

```



\*\*3. Start the backend\*\*



```powershell

cd backend

python -m uvicorn main:app --reload

```



\*\*4. Start the frontend\*\*



In a separate terminal:



```powershell

cd frontend

npm install

npm run dev

```



\*\*5. Start the dashboard\*\*



In another terminal, from the project root:



```powershell

python -m streamlit run analytics/app.py

```



The application will be available at:



\- Storefront: http://localhost:5173

\- Backend: http://127.0.0.1:8000

\- API documentation: http://127.0.0.1:8000/docs

\- Analytics dashboard: http://localhost:8501



\## A note about the data



I used a historical coffee shop sales dataset from Maven Analytics to explore sales patterns and build the historical analytics section.



The live dashboard is connected separately to SLOWBREW's own SQLite database. This distinction matters because historical sample transactions are not actual orders placed through SLOWBREW.



\## What's next?



There's still more I'd like to build:

\- Complete the website checkout flow.

\- Add owner login and dashboard access control.

\- Integrate online payments.

\- Explore AI-powered sales insights and forecasting.

\- Improve inventory management.



\## A bit about me



I'm Shloka, a Computer Science undergraduate who enjoys building things, experimenting with data, and figuring out how software can solve practical business problems.



This project is an ongoing attempt to bring software development and analytics together in one place.



\*\*If you're curious, feel free to explore the code!\*\*



\[GitHub](https://github.com/Shloka-123) · \[LinkedIn](https://www.linkedin.com/in/shloka-bhavani-1240982b5/)



\---



\*Made with coffee, curiosity, and a lot of debugging. ☕\*

