
import { useState, useEffect } from "react";
import API from "./api/axios";
import "./App.css";

function App() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState("home");
  const [activeCategory, setActiveCategory] = useState("All");
  const [sortOrder, setSortOrder] = useState("default");

  const [products, setProducts] = useState([]);
  const [productsLoading, setProductsLoading] = useState(true);

  const [selectedProduct, setSelectedProduct] = useState(null);

  const [cart, setCart] = useState([]);
  const [cartOpen, setCartOpen] = useState(false);

  // FETCH PRODUCTS FROM BACKEND
  useEffect(() => {
    const fetchProducts = async () => {
      try {
        const response = await API.get("/products");

        const formattedProducts = response.data.map((product) => ({
          ...product,
          price: Number(product.price),
          roast: product.roast || "Medium",
          description:
            product.description ||
            "Thoughtfully selected coffee, crafted for a beautiful cup.",
          image:
            product.image ||
            "https://images.unsplash.com/photo-1447933601403-0c6688de566e?w=800",
        }));

        setProducts(formattedProducts);
      } catch (error) {
        console.error("Error fetching products:", error);
      } finally {
        setProductsLoading(false);
      }
    };

    fetchProducts();
  }, []);

  // ADD PRODUCT TO CART
  const addToCart = (product) => {
    setCart((currentCart) => {
      const existing = currentCart.find(
        (item) => item.id === product.id
      );

      if (existing) {
        return currentCart.map((item) =>
          item.id === product.id
            ? { ...item, quantity: item.quantity + 1 }
            : item
        );
      }

      return [...currentCart, { ...product, quantity: 1 }];
    });

    setSelectedProduct(null);
    setCartOpen(true);
  };

  // UPDATE PRODUCT QUANTITY
  const updateQuantity = (id, change) => {
    setCart((currentCart) =>
      currentCart
        .map((item) =>
          item.id === id
            ? { ...item, quantity: item.quantity + change }
            : item
        )
        .filter((item) => item.quantity > 0)
    );
  };

  // REMOVE PRODUCT FROM CART
  const removeFromCart = (id) => {
    setCart((currentCart) =>
      currentCart.filter((item) => item.id !== id)
    );
  };

  // CART COUNT
  const cartCount = cart.reduce(
    (total, item) => total + item.quantity,
    0
  );

  // CART TOTAL
  const cartTotal = cart.reduce(
    (total, item) => total + item.price * item.quantity,
    0
  );

  // PRODUCT CATEGORIES
  const categories = [
    "All",
    "Coffee Beans",
    "Blends",
    "Cold Brew",
    "Ground Coffee",
  ];

  // FILTER AND SORT PRODUCTS
  const filteredProducts = [...products]
    .filter(
      (product) =>
        activeCategory === "All" ||
        product.category === activeCategory
    )
    .sort((a, b) => {
      if (sortOrder === "low") return a.price - b.price;
      if (sortOrder === "high") return b.price - a.price;
      return Number(a.id) - Number(b.id);
    });

  return (
  <>
    {currentPage === "dashboard" ? (
      <main className="dashboard-page">
        <nav className="navbar">
          <a
            href="#home"
            className="logo"
            onClick={(e) => {
              e.preventDefault();
              setCurrentPage("home");
            }}
          >
            SLOW<span>BREW.</span>
          </a>

          <button
            className="nav-order-button"
            onClick={() => setCurrentPage("home")}
          >
            BACK TO STORE
          </button>
        </nav>

        <section className="dashboard-heading">
          <p className="section-eyebrow">SLOWBREW MANAGEMENT</p>
          <h1>Business Dashboard</h1>
          <p>Track your sales, customers and inventory.</p>
        </section>

        <iframe
          src="http://localhost:8501"
          title="SLOWBREW Owner Dashboard"
          className="dashboard-frame"
        />
      </main>
    ) : (
      <main>

      {/* NAVIGATION */}
      <nav className="navbar" id="home">

        <a href="#home" className="logo">
          SLOW<span>BREW.</span>
        </a>

        <div className={`nav-links ${menuOpen ? "active" : ""}`}>
          <a href="#home" onClick={() => setMenuOpen(false)}>
            Home
          </a>

          <a href="#story" onClick={() => setMenuOpen(false)}>
            Our Story
          </a>

          <a href="#shop" onClick={() => setMenuOpen(false)}>
            Shop
          </a>

          <a href="#contact" onClick={() => setMenuOpen(false)}>
            Contact
          </a>
          <button
  className="dashboard-nav-link"
  onClick={() => {
    setCurrentPage("dashboard");
    setMenuOpen(false);
  }}
>
  Owner Dashboard ↗
</button>
        </div>

        <div className="nav-actions">

          <button
            className="bag-button"
            onClick={() => setCartOpen(true)}
          >
            BAG ({cartCount})
          </button>

          <a href="#shop" className="nav-order-button">
            ORDER NOW
          </a>

          <button
            className="menu-toggle"
            onClick={() => setMenuOpen(!menuOpen)}
            aria-label="Toggle navigation"
          >
            {menuOpen ? "✕" : "☰"}
          </button>

        </div>
      </nav>


      {/* HERO SECTION */}
      <section className="hero">

        <div className="hero-content">

          <p className="hero-eyebrow">
            THE ART OF SLOW COFFEE
          </p>

          <h1>
            Good things
            <br />
            take time.
          </h1>

          <p className="hero-description">
            Thoughtfully sourced coffee. Carefully roasted.
            Made for the moments that matter.
          </p>

          <div className="hero-buttons">

            <a href="#shop" className="primary-button">
              EXPLORE OUR COFFEE
            </a>

            <a href="#story" className="secondary-button">
              DISCOVER OUR STORY
            </a>

          </div>

        </div>

        <div className="hero-bottom">
          <span>EST. 2026</span>
          <span>CRAFTED WITH INTENTION</span>
        </div>

      </section>


      {/* INTRODUCTION */}
      <section className="intro-strip">
        <p>NOT JUST COFFEE. A MOMENT TO YOURSELF.</p>
      </section>


      {/* OUR STORY */}
      <section className="story-section" id="story">

        <div className="story-image">

          <img
            src="https://images.unsplash.com/photo-1442512595331-e89e73853f31?w=1000"
            alt="Coffee being prepared"
            loading="lazy"
          />

        </div>

        <div className="story-content">

          <p className="section-eyebrow">
            OUR PHILOSOPHY
          </p>

          <h2>
            A little less rush.
            <br />
            A little more ritual.
          </h2>

          <p>
            At SLOWBREW, we believe coffee deserves more than
            a passing moment. It deserves attention, patience
            and care.
          </p>

          <p>
            From carefully selected beans to thoughtful
            roasting, every detail is part of creating
            something worth slowing down for.
          </p>

          <div className="story-values">

            <div>
              <h3>01.</h3>
              <p>Sourced with Care</p>
            </div>

            <div>
              <h3>02.</h3>
              <p>Roasted with Precision</p>
            </div>

            <div>
              <h3>03.</h3>
              <p>Brewed with Passion</p>
            </div>

          </div>

        </div>
      </section>


      {/* SHOP SECTION */}
      <section className="shop-section" id="shop">

        <div className="shop-heading">

          <div>
            <p className="section-eyebrow">
              THE SLOWBREW COLLECTION
            </p>

            <h2>Find your perfect cup.</h2>
          </div>

          <p>
            Thoughtfully selected coffee for every kind
            of coffee moment.
          </p>

        </div>


        {/* CATEGORY FILTERS */}
        <div className="shop-controls">

          <div className="category-filters">

            {categories.map((category) => (

              <button
                key={category}
                className={
                  activeCategory === category
                    ? "filter-active"
                    : ""
                }
                onClick={() => setActiveCategory(category)}
              >
                {category}
              </button>

            ))}

          </div>

          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value)}
            aria-label="Sort products by price"
          >

            <option value="default">
              Featured
            </option>

            <option value="low">
              Price: Low to High
            </option>

            <option value="high">
              Price: High to Low
            </option>

          </select>

        </div>


        {/* PRODUCT GRID */}
        {productsLoading ? (

          <p>Brewing our collection...</p>

        ) : products.length === 0 ? (

          <p>No products available right now.</p>

        ) : filteredProducts.length === 0 ? (

          <p>No products found in this category.</p>

        ) : (

          <div className="product-grid">

            {filteredProducts.map((product) => (

              <article
                className="product-card"
                key={product.id}
              >

                <div
                  className="product-image"
                  onClick={() => setSelectedProduct(product)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      setSelectedProduct(product);
                    }
                  }}
                >

                  <img
                    src={product.image}
                    alt={product.name}
                    loading="lazy"
                  />

                  <span className="product-view">
                    VIEW DETAILS ↗
                  </span>

                </div>


                <div className="product-info">

                  <p>{product.category}</p>

                  <div className="product-title-row">

                    <h3
                      onClick={() => setSelectedProduct(product)}
                      style={{ cursor: "pointer" }}
                    >
                      {product.name}
                    </h3>

                    <span>
                      ${product.price.toFixed(2)}
                    </span>

                  </div>

                  <span className="product-roast">
                    {product.roast} Roast
                  </span>

                  <button
                    className="add-button"
                    onClick={() => addToCart(product)}
                  >
                    ADD TO BAG +
                  </button>

                </div>

              </article>

            ))}

          </div>

        )}

      </section>


      {/* PRODUCT DETAILS POPUP */}
      {selectedProduct && (

        <div
          className="product-modal-overlay"
          onClick={() => setSelectedProduct(null)}
        >

          <div
            className="product-modal"
            onClick={(e) => e.stopPropagation()}
          >

            <button
              className="modal-close"
              onClick={() => setSelectedProduct(null)}
              aria-label="Close product details"
            >
              ×
            </button>

            <img
              src={selectedProduct.image}
              alt={selectedProduct.name}
            />

            <div className="modal-content">

              <p className="modal-category">
                {selectedProduct.category}
              </p>

              <h2>{selectedProduct.name}</h2>

              <p>{selectedProduct.description}</p>

              <p>
                Roast: {selectedProduct.roast}
              </p>

              <h3>
                ${selectedProduct.price.toFixed(2)}
              </h3>

              <button
                onClick={() => addToCart(selectedProduct)}
              >
                ADD TO BAG
              </button>

            </div>

          </div>

        </div>

      )}


      {/* SHOPPING CART */}
      {cartOpen && (

        <div
          className="cart-overlay"
          onClick={() => setCartOpen(false)}
        >

          <div
            className="cart-drawer"
            onClick={(e) => e.stopPropagation()}
          >

            <div className="cart-header">

              <h2>Your Bag ({cartCount})</h2>

              <button
                onClick={() => setCartOpen(false)}
                aria-label="Close cart"
              >
                ×
              </button>

            </div>


            {cart.length === 0 ? (

              <p className="empty-cart">
                Your bag is currently empty.
              </p>

            ) : (

              <>

                <div className="cart-items">

                  {cart.map((item) => (

                    <div
                      className="cart-item"
                      key={item.id}
                    >

                      <img
                        src={item.image}
                        alt={item.name}
                      />

                      <div className="cart-item-info">

                        <h3>{item.name}</h3>

                        <p>
                          ${item.price.toFixed(2)}
                        </p>

                        <div className="quantity-controls">

                          <button
                            onClick={() =>
                              updateQuantity(item.id, -1)
                            }
                          >
                            −
                          </button>

                          <span>{item.quantity}</span>

                          <button
                            onClick={() =>
                              updateQuantity(item.id, 1)
                            }
                          >
                            +
                          </button>

                        </div>

                        <button
                          className="remove-item"
                          onClick={() => removeFromCart(item.id)}
                        >
                          Remove
                        </button>

                      </div>

                    </div>

                  ))}

                </div>


                <div className="cart-footer">

                  <div className="cart-total">

                    <span>Subtotal</span>

                    <strong>
                      ${cartTotal.toFixed(2)}
                    </strong>

                  </div>

                  <button
                    className="checkout-button"
                    onClick={() => {
                      alert(
                        "Checkout will be built in our next step!"
                      );
                    }}
                  >
                    PROCEED TO CHECKOUT
                  </button>

                </div>

              </>

            )}

          </div>

        </div>

      )}


      {/* FOOTER */}
      <footer className="footer" id="contact">

        <div className="footer-main">

          <div className="footer-brand">

            <h2>
              SLOW<span>BREW.</span>
            </h2>

            <p>
              Good coffee. Thoughtfully sourced.
              <br />
              Beautifully made.
            </p>

          </div>


          <div className="footer-column">

            <h4>EXPLORE</h4>

            <a href="#home">Home</a>
            <a href="#story">Our Story</a>
            <a href="#shop">Shop Coffee</a>

          </div>


          <div className="footer-column">

            <h4>GET IN TOUCH</h4>

            <a href="#contact">Contact</a>
            <a href="#shop">Our Collection</a>

          </div>


          <div className="footer-newsletter">

            <h4>A LITTLE COFFEE IN YOUR INBOX.</h4>

            <p>
              Discover new roasts, stories and everything
              brewing at SLOWBREW.
            </p>

            <a href="mailto:hello@slowbrew.example">
              STAY CONNECTED ↗
            </a>

          </div>

        </div>


        <div className="footer-bottom">

          <span>
            © 2026 SLOWBREW. ALL RIGHTS RESERVED.
          </span>

          <span>
            CRAFTED WITH INTENTION · NEW YORK
          </span>

        </div>

      </footer>

           </main>
    )}
  </>
  );
}

export default App;
