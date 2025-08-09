console.log("MediCare+ Online Medical System Loaded Successfully!");

// Switch between Login and Signup forms
function switchForm(formType) {
    const loginForm = document.getElementById('login-form');
    const signupForm = document.getElementById('signup-form');

    if (formType === 'signup') {
        loginForm.classList.remove('active');
        signupForm.classList.add('active');
    } else {
        signupForm.classList.remove('active');
        loginForm.classList.add('active');
    }
}

// Redirect to Home
function goHome() {
    window.location.href = "index.html"; 
}

document.addEventListener("DOMContentLoaded", function () {
    // ---------- Doctor Filtering ----------
    const checkboxes = document.querySelectorAll('input[name="specialty"]');
    const resultsDiv = document.querySelector(".row.g-4");

    if (checkboxes.length > 0 && resultsDiv) {
        function filterDoctors() {
            const selectedSpecialties = Array.from(checkboxes)
                .filter(checkbox => checkbox.checked)
                .map(checkbox => checkbox.nextElementSibling.textContent.trim());

            fetch("http://127.0.0.1:5000/filter_doctors", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ specialties: selectedSpecialties })
            })
            .then(response => response.json())
            .then(doctors => {
                displayDoctors(doctors);
            })
            .catch(error => {
                console.error("Error fetching doctors:", error);
            });
        }

        function displayDoctors(doctors) {
    resultsDiv.innerHTML = "";

    if (doctors.length === 0) {
        resultsDiv.innerHTML = "<p>No doctors found for the selected specialties.</p>";
        return;
    }

    doctors.forEach(doctor => {
        // Ensure the image path starts with /static/images/
        let imagePath = doctor.image_url;
        if (!imagePath.startsWith("/static/images/")) {
            imagePath = "/static/images/" + imagePath.replace(/^.*[\\/]/, '');
        }
        const card = `
            <div class="col-md-12 mb-4 doctor-card" data-specialty="${doctor.specialty}">
                <div class="card card-doctor flex-row">
                    <img src="${imagePath}" alt="${doctor.name}" onerror="this.onerror=null;this.src='/static/images/default_doctor.png';">
                    <div class="card-body">
                        <h5 class="card-title">${doctor.name}</h5>
                        <p class="text-muted mb-1">${doctor.experience}</p>
                        <p class="mb-1">${doctor.qualifications}</p>
                        <p class="availability">🕒 ${doctor.availability}</p>
                        <button class="btn btn-warning btn-book text-dark"
                            data-bs-toggle="modal" data-bs-target="#appointmentModal"
                            data-doctor='${JSON.stringify({
                                name: doctor.name,
                                image: imagePath,
                                spec: doctor.specialty,
                                time: doctor.availability
                            })}'>Book Appointment →</button>
                    </div>
                </div>
            </div>
        `;
        resultsDiv.innerHTML += card;
    });

    initAppointmentButtons(); // Important to rebind modal buttons
}

        checkboxes.forEach(checkbox => {
            checkbox.addEventListener("change", filterDoctors);
        });

        filterDoctors();
    }

    // ---------- Appointment Modal Logic ----------
    function initAppointmentButtons() {
        document.querySelectorAll('.btn-book').forEach(function(button) {
            button.addEventListener('click', function() {
                const doctorDataAttr = this.getAttribute('data-doctor');
                if (!doctorDataAttr) {
                    console.error("No doctor data found for this button.");
                    return;
                }
                try {
                    const doctorData = JSON.parse(doctorDataAttr);
                    document.getElementById("modalDoctorImage").src = doctorData.image;
                    document.getElementById("modalDoctorName").textContent = doctorData.name;
                    document.getElementById("modalDoctorSpec").textContent = doctorData.spec;
                    document.getElementById("modalDoctorTime").textContent = doctorData.time;
                } catch (error) {
                    console.error("Invalid doctor data:", error);
                }
            });
        });
    }
    initAppointmentButtons();

    // Handle appointment form submission
    const appointmentForm = document.getElementById("appointmentForm");
    if (appointmentForm) {
        appointmentForm.addEventListener("submit", function (e) {
            e.preventDefault();

            const name = document.getElementById("patientName").value;
            const email = document.getElementById("patientEmail").value;
            const date = document.getElementById("appointmentDate").value;
            const doctorName = document.getElementById("modalDoctorName").textContent;

            fetch("http://127.0.0.1:5000/book_appointment", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name, email, date, doctor: doctorName })
            })
            .then(response => response.json())
            .then(data => {
                if (data.status === "success") {
                    alert("Appointment booked successfully!");
                    const modal = bootstrap.Modal.getInstance(document.getElementById("appointmentModal"));
                    modal.hide();
                    appointmentForm.reset();
                } else {
                    alert(`Failed to book appointment: ${data.message}`);
                }
            })
            .catch(error => {
                console.error("Error:", error);
                alert("An error occurred while booking the appointment. Please try again.");
            });
        });
    }

    // ---------- Add to Cart ----------
    const addButtons = document.querySelectorAll(".add-btn");

    addButtons.forEach(button => {
        button.addEventListener("click", function () {
            const product = {
                id: this.getAttribute("data-id"),
                name: this.getAttribute("data-name"),
                price: this.getAttribute("data-price"),
                mrp: this.getAttribute("data-mrp"),
                offer: this.getAttribute("data-offer"),
                image: this.getAttribute("data-image")
            };

            // Save product in local storage (cart simulation)
            let cart = JSON.parse(localStorage.getItem("cart")) || [];
            cart.push(product);
            localStorage.setItem("cart", JSON.stringify(cart));

            alert(`${product.name} added to cart.`);
        });
    });

    // ---------- Diagnosis Form ----------
    const diagnosisForm = document.getElementById("diagnosisForm");
    const diagnosisResult = document.getElementById("diagnosisResult");

    if (diagnosisForm && diagnosisResult) {
        diagnosisForm.addEventListener("submit", function (e) {
            e.preventDefault();
            const symptoms = document.getElementById("symptoms").value;

            fetch("/predict", {
                method: "POST",
                headers: { "Content-Type": "application/x-www-form-urlencoded" },
                body: "symptoms=" + encodeURIComponent(symptoms)
            })
            .then(response => response.text())
            .then(html => {
                diagnosisResult.classList.remove("d-none");
                diagnosisResult.innerHTML = html;
            });
        });
    }
});