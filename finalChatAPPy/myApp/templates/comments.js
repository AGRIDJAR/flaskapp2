// document.addEventListener('DOMContentLoaded', () => {
//   const form = document.querySelector('#commentForm');

//   if (form) {
//     form.addEventListener('submit', function (e) {
//       e.preventDefault();

//       const formData = new FormData(form);

//       fetch('/comment_media', {
//         method: 'POST',
//         body: formData
//       })
//       .then(response => response.json())
//       .then(data => {
//         // Check both 'status' and 'success' keys
//         if (data.status === 'success' || data.success === true) {
//           alert('Comment added!');
//           form.reset();
//         } else {
//           alert('Failed: ' + (data.message || 'Unknown error'));
//         }
//       })
//       .catch(error => {
//         alert('Error: ' + error);
//       });
//     });
//   }
// });

<script src="{{ url_for('static', filename='js/comments.js') }}"></script>
