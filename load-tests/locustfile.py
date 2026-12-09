from locust import HttpUser,task,between
class Learner(HttpUser):
 wait_time=between(1,5)
 def on_start(self):
  self.client.post('/api/v1/auth/login',json={'email':'testcourse@gmail.com','password':'test@12345'},headers={'Origin':'http://localhost:3000'})
 @task
 def browse(self): self.client.get('/api/v1/courses')
