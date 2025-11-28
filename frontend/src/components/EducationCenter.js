import React, { useState, useEffect } from 'react';
import { BookOpen, Brain, Shield, TrendingUp } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const EducationCenter = () => {
  const [content, setContent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedTopic, setSelectedTopic] = useState('discipline');

  useEffect(() => {
    loadContent();
  }, []);

  const loadContent = async () => {
    try {
      const response = await axios.get(`${API}/education`);
      setContent(response.data);
    } catch (error) {
      console.error('Error loading education content:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="text-center py-8">טוען...</div>;
  }

  const topics = [
    { id: 'discipline', title: 'משמעת', icon: Brain, color: 'text-purple-400' },
    { id: 'risk_management', title: 'ניהול הון', icon: Shield, color: 'text-green-400' },
    { id: 'psychology', title: 'פסיכולוגיה', icon: TrendingUp, color: 'text-blue-400' }
  ];

  const currentTopic = content?.content[selectedTopic];

  return (
    <div className="space-y-6">
      {/* Header */}
      <Card className="glass border-slate-700/50">
        <CardHeader>
          <div className="flex items-center gap-3">
            <BookOpen className="w-8 h-8 text-cyan-400" />
            <div>
              <CardTitle className="text-3xl">מרכז לימוד</CardTitle>
              <CardDescription className="text-lg">למד את הכלים להצלחה במסחר</CardDescription>
            </div>
          </div>
        </CardHeader>
      </Card>

      <Tabs defaultValue="topics" className="w-full">
        <TabsList className="glass w-full md:w-auto">
          <TabsTrigger value="topics">נושאים</TabsTrigger>
          <TabsTrigger value="guide">מדריך מלא</TabsTrigger>
        </TabsList>

        {/* Topics Tab */}
        <TabsContent value="topics" className="space-y-6">
          {/* Topic Selection */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {topics.map((topic) => {
              const Icon = topic.icon;
              const isActive = selectedTopic === topic.id;
              return (
                <Button
                  key={topic.id}
                  onClick={() => setSelectedTopic(topic.id)}
                  className={`h-auto p-6 ${
                    isActive
                      ? 'bg-gradient-to-r from-cyan-500/20 to-blue-500/20 border-2 border-cyan-500'
                      : 'glass border-slate-700'
                  }`}
                  variant="outline"
                >
                  <div className="text-right w-full">
                    <Icon className={`w-8 h-8 ${topic.color} mx-auto mb-2`} />
                    <div className="text-xl font-bold">{topic.title}</div>
                  </div>
                </Button>
              );
            })}
          </div>

          {/* Topic Content */}
          {currentTopic && (
            <Card className="glass border-slate-700/50">
              <CardHeader>
                <CardTitle className="text-2xl">{currentTopic.title}</CardTitle>
                <CardDescription>{currentTopic.description}</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="prose prose-invert max-w-none" dir="rtl">
                  <ReactMarkdown>{currentTopic.content}</ReactMarkdown>
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Guide Tab */}
        <TabsContent value="guide">
          <Card className="glass border-slate-700/50">
            <CardHeader>
              <CardTitle className="text-2xl">📚 המדריך המלא למסחר מוצלח</CardTitle>
              <CardDescription>תכנית 6 חודשים להצלחה</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="prose prose-invert max-w-none" dir="rtl">
                <ReactMarkdown>{content?.guide}</ReactMarkdown>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default EducationCenter;
