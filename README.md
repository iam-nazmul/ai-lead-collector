# Server

```
ssh nazmul@31.220.94.35
```

### Init bench
```
bench init --frappe-branch version-16 FOODSERVICE_OPERATIONS_PLATFORM
```

### Create new site
```
bench new-site cafe.localhost
bench new-site ritmise.glascutr.com
```





### Get app
```
bench get-app erpnext --branch version-16
bench get-app hrms --branch version-16
bench get-app crm --branch main
bench get-app  helpdesk --branch main
bench get-app telephony --branch develop

bench get-app https://github.com/The-commit-company/commit

```


### Install app

```
bench --site cafe.localhost install-app erpnext hrms crm helpdesk telephony
bench --site ritmise.localhost install-app erpnext ritmise

bench --site ritmise.localhost install-app commit

# https://ritmise.localhost:8000/commit

```

### Start bench

```
bench start
```

### Bench version
```
bench version
```


### CMD
```
sudo chmod -R 777 .

bench config dns_multitenant on

bench set-config -g developer_mode 1

bench config http_timeout 400000


bench --site ritmise.localhost add-to-hosts

```

### Create New app `cafe_ops`

```
bench new-app cafe_ops

bench --site cafe.localhost install-app cafe_ops
```

---

## ritmise.localhost

```
bench new-app ritmise

bench new-site ritmise.localhost 

bench --site ritmise.localhost add-to-hosts

bench --site ritmise.localhost migrate

bench build


```



---

Here's a complete guide to building a frontend app with Vue 3 + Frappe UI:

---

## 1. Scaffold the Project

```bash
npm create vite@latest my-app -- --template vue
cd my-app
npm install
```

---

## 2. Install Dependencies

```bash
# Tailwind v3 (frappe-ui doesn't support v4)
npm install -D tailwindcss@3 postcss autoprefixer

# Frappe UI
npm install frappe-ui

# Vue Router (recommended)
npm install vue-router@4
```

Initialize Tailwind:

```bash
npx tailwindcss init -p
```

---

## 3. Configure Tailwind

```js
// tailwind.config.js
module.exports = {
  presets: [require('frappe-ui/tailwind/preset.js')],
  content: [
    './index.html',
    './src/**/*.{vue,js,ts}',
    './node_modules/frappe-ui/src/components/**/*.{vue,js,ts}',
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
```

---

## 4. Setup CSS

```css
/* src/index.css */
@tailwind base;
@tailwind components;
@tailwind utilities;
```

---

## 5. Setup `main.js`

```js
import { createApp } from 'vue'
import { FrappeUI } from 'frappe-ui'
import router from './router'
import App from './App.vue'
import './index.css'
import 'frappe-ui/dist/frappe-ui.css'

const app = createApp(App)
app.use(router)
app.use(FrappeUI)
app.mount('#app')
```

---

## 6. Setup Router

```js
// src/router.js
import { createRouter, createWebHistory } from 'vue-router'
import Home from './pages/Home.vue'
import Login from './pages/Login.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Home },
    { path: '/login', component: Login },
  ],
})
```

---

## 7. Project Structure

```
src/
├── components/       # Reusable components
├── pages/            # Route-level pages
│   ├── Home.vue
│   └── Login.vue
├── router.js
├── main.js
└── index.css
```

---

## 8. Example Pages

**Login Page** — using Frappe UI's `Button` and `TextInput`:

```vue
<!-- src/pages/Login.vue -->
<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-50">
    <div class="bg-white rounded-xl shadow p-8 w-full max-w-sm space-y-4">
      <h1 class="text-xl font-semibold text-gray-800">Sign In</h1>

      <FormControl
        label="Email"
        type="email"
        v-model="email"
        placeholder="you@example.com"
      />
      <FormControl
        label="Password"
        type="password"
        v-model="password"
        placeholder="••••••••"
      />

      <Button
        variant="solid"
        theme="blue"
        class="w-full"
        :loading="loading"
        @click="handleLogin"
      >
        Sign In
      </Button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Button, FormControl } from 'frappe-ui'

const email = ref('')
const password = ref('')
const loading = ref(false)

async function handleLogin() {
  loading.value = true
  // your login logic here
  loading.value = false
}
</script>
```

**Home Page** — using `ListView` and `Dialog`:

```vue
<!-- src/pages/Home.vue -->
<template>
  <div class="p-6 space-y-4">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-800">Tasks</h1>
      <Button variant="solid" theme="blue" @click="showDialog = true">
        Add Task
      </Button>
    </div>

    <!-- List -->
    <div class="bg-white rounded-xl shadow divide-y">
      <div
        v-for="task in tasks"
        :key="task.id"
        class="flex items-center justify-between px-4 py-3"
      >
        <span class="text-gray-700">{{ task.title }}</span>
        <Badge :label="task.status" :theme="task.status === 'Done' ? 'green' : 'orange'" />
      </div>
    </div>

    <!-- Add Task Dialog -->
    <Dialog
      v-model="showDialog"
      :options="{
        title: 'New Task',
        actions: [
          { label: 'Add', variant: 'solid', theme: 'blue', onClick: addTask },
          { label: 'Cancel', onClick: () => (showDialog = false) },
        ],
      }"
    >
      <template #body-content>
        <FormControl label="Task Title" v-model="newTask" placeholder="Enter task..." />
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Button, Badge, Dialog, FormControl } from 'frappe-ui'

const showDialog = ref(false)
const newTask = ref('')
const tasks = ref([
  { id: 1, title: 'Setup project', status: 'Done' },
  { id: 2, title: 'Build UI', status: 'In Progress' },
])

function addTask() {
  if (newTask.value.trim()) {
    tasks.value.push({
      id: Date.now(),
      title: newTask.value,
      status: 'In Progress',
    })
    newTask.value = ''
    showDialog.value = false
  }
}
</script>
```

---

## 9. Commonly Used Frappe UI Components

| Component | Usage |
|---|---|
| `Button` | Actions, form submits |
| `FormControl` | Text, email, password inputs |
| `Dialog` | Modals and confirmations |
| `Badge` | Status labels |
| `Dropdown` | Menu dropdowns |
| `Tabs` | Tab navigation |
| `Tooltip` | Hover hints |
| `Spinner` | Loading states |
| `ListView` | Data lists |
| `Breadcrumbs` | Page navigation |

---

## 10. Connecting to Frappe Backend (optional)

Frappe UI ships built-in resource helpers for calling Frappe APIs:

```js
import { createResource } from 'frappe-ui'

const todos = createResource({
  url: 'frappe.client.get_list',
  params: { doctype: 'ToDo', fields: ['name', 'description', 'status'] },
  auto: true, // fetch on mount
})

// In template:
// todos.data, todos.loading, todos.error
```

This is the fastest way to build Frappe-connected frontends without writing manual `fetch` calls.



Inventory 
  Supplier
  Purchase
  Customer
  Sales
Stock
  Item
  Critical Item Counts and Low Stock
  Baked Goods and Perishables
  Stockout Tracking

Daily Operations
Task Management
Reporting and Owner Dashboard




# Sidebar

Dashboard

Inventory
  Item
  Stock Entry
  Stock Balance (Report)

Parties
  Customer
  Supplier
  Master Data
    Customer Group
    Supplier Group

Settings
  User Profile
  System Settings




```
Analyze the app crm in my apps directory how they handled the Dynamic form layout kept in a json. I want to bring the approch in ritmise app. stating with the item form. also bring the dynamic listview from crm
```




http://ritmise.localhost:8000/api/v2/document/Item

http://ritmise.localhost:8000/api/v2/document/Item?fields=%22*%22

http://ritmise.localhost:8000/api/method/frappe.desk.form.load.getdoctype?doctype=Item

https://ritmise.localhost:8000/commit

bench get-app https://github.com/The-commit-company/commit




```

There are 4 types of roles in Ritmise:
For Those Type of roles which text should we use?

Admin/Owner ---> ?
Manager ---> ?
Captain/Supervisor ---> ?
Staff ---> ?

```# ai-lead-collector
